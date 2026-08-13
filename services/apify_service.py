import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from apify_client import ApifyClient
from config import APIFY_API_TOKEN


class SearchTechnicalError(Exception):
    """
    Raised when the search actor never produced a usable result because it
    kept erroring out (e.g. the `/ratingCount must be string` schema bug,
    or a run that crashed outright) - as opposed to a clean run that
    genuinely found zero organic results. This distinction matters
    because "the search provider is having trouble" and "this company
    has no findable web presence" call for very different messages to
    the person reading the report - the former is worth retrying, the
    latter usually isn't.
    """
    pass


class ApifyService:
    def __init__(self):
        self.client = ApifyClient(APIFY_API_TOKEN)

    def test_connection(self):
        """Test whether the Apify API token is valid."""
        try:
            user = self.client.user().get()

            return {
                "success": True,
                "username": user.username,
                "name": user.profile.name,
                "plan": user.plan.id,
                "email": user.email,
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    def _run_search_once(self, run_input: dict):
        """
        A single actor call, no retry logic - returns (items, error).
        error is the exception if the call raised, else None.
        """
        try:
            run = self.client.actor(
                "searchapi/google-search-scraper"
            ).call(run_input=run_input)

            dataset = self.client.dataset(run.default_dataset_id)
            items = list(dataset.iterate_items())
            return items, None

        except Exception as e:
            return [], e

    def _run_search(self, run_input: dict, max_retries: int = 2, backoff_seconds: int = 2):
        """
        Runs the Google search actor with SERIAL retries (attempt, wait,
        attempt again). Used for the reputation search, where a slower
        but cheaper (fewer concurrent actor runs) retry strategy is fine
        since a failure here is a safe, neutral outcome either way (see
        search_reputation).

        The `searchapi/google-search-scraper` actor intermittently crashes
        mid-run with an upstream schema-validation error
        (`/ratingCount must be string`) that has nothing to do with the
        query itself - it's a bug in how the actor serializes some SERP
        rich-result items. When that happens the whole run fails and the
        dataset is empty, even though Google clearly had results.

        Returns (items, had_technical_error). had_technical_error is True
        only when at least one attempt actually raised (actor crash,
        network error, schema-validation error, etc.) - not when a run
        completed cleanly but simply found no organic results.
        """
        last_error = None
        had_technical_error = False

        for attempt in range(1, max_retries + 1):
            items, error = self._run_search_once(run_input)

            if error is not None:
                last_error = error
                had_technical_error = True
                print(f"Apify search attempt {attempt}/{max_retries} failed: {error}")
            else:
                organic_items = [i for i in items if i.get("type") == "organic"]
                if organic_items:
                    return items, had_technical_error
                last_error = "Run succeeded but returned no organic results"

            if attempt < max_retries:
                time.sleep(backoff_seconds)

        print(f"Apify search failed after {max_retries} attempts. Last error: {last_error}")
        return [], had_technical_error

    def _run_search_race(self, run_input: dict, max_parallel: int = 2):
        """
        Runs up to `max_parallel` actor calls CONCURRENTLY and returns as
        soon as the first one comes back with usable organic results,
        instead of retrying serially (attempt -> wait for full result ->
        retry -> wait again). Used for the identity search, which is on
        the critical path and blocks the whole report.

        Each individual actor run already takes ~10-50s on its own
        (container cold start + native extraction + HTTP-proxy fallback,
        per the schema-validation bug described in _run_search), so
        3 serial attempts could take up to ~2-3 minutes in the worst
        case. Racing them concurrently bounds the wait to roughly the
        duration of a single attempt instead of the sum of several,
        since the actor's failure looks probabilistic per-attempt rather
        than query-dependent (a retry "hoping this SERP fetch doesn't
        surface a rating item" is exactly the kind of thing that
        benefits from being tried at the same time rather than one after
        another).

        Any still-running attempts are left to finish in the background
        and their results discarded - there's no cheap way to cancel an
        in-flight Apify actor run from here, but that's a wasted actor
        run, not a correctness issue.

        Returns (items, had_technical_error) with the same meaning as
        _run_search.
        """
        had_technical_error = False
        last_error = None

        with ThreadPoolExecutor(max_workers=max_parallel) as executor:
            futures = [executor.submit(self._run_search_once, run_input) for _ in range(max_parallel)]

            for future in as_completed(futures):
                items, error = future.result()

                if error is not None:
                    had_technical_error = True
                    last_error = error
                    print(f"Apify parallel search attempt failed: {error}")
                    continue

                organic_items = [i for i in items if i.get("type") == "organic"]
                if organic_items:
                    return items, had_technical_error

                last_error = "Run succeeded but returned no organic results"

        print(f"Apify parallel search: no attempt produced organic results. Last error: {last_error}")
        return [], had_technical_error

    def search_company(self, company_name: str):

        run_input = {
            "query": f"{company_name} official website",
            "maxItems": 10,
        }

        # Critical path (report can't proceed without this) - race 2
        # attempts concurrently rather than retrying serially, since
        # that's the main driver of end-to-end wait time (see
        # _run_search_race).
        results, had_technical_error = self._run_search_race(run_input, max_parallel=2)

        organic_results = []

        for item in results:

            if item.get("type") != "organic":
                continue

            organic_results.append({
                "title": item.get("title", ""),
                "website": item.get("link", ""),
                "domain": item.get("domain", ""),
                "snippet": item.get("snippet", "")
            })

        if not organic_results:
            if had_technical_error:
                # Every attempt hit a real error (not just "zero results") -
                # this is a search-provider problem, not evidence the
                # company doesn't exist online. Surfacing it as a plain
                # "no company found" would be misleading.
                raise SearchTechnicalError(
                    f"The search provider repeatedly failed to return results for "
                    f"'{company_name}' (technical error on every attempt, not a clean "
                    f"'no results' response). This is very likely a temporary issue "
                    f"with the search provider - try again in a few minutes."
                )
            return None

        primary = organic_results[0]

        return {
            "company": company_name,
            "website": primary["website"],
            "domain": primary["domain"],
            "title": primary["title"],
            "snippet": primary["snippet"],

            "sources": organic_results
        }

    def search_reputation(self, company_name: str):

        # NOTE: deliberately does NOT include "reviews". Including it makes
        # Google render star-rating rich snippets on the SERP far more
        # often, and those snippets are exactly what triggers the actor's
        # 'ratingCount must be string' schema-validation crash - the run
        # logs show the reputation query failing this way far more than
        # the plain "official website" query. Dropping it cut failures
        # dramatically in testing.
        query = (
            f"{company_name} fraud OR lawsuit OR scam "
            f"OR bankruptcy OR sanctions OR blacklisted"
        )

        run_input = {
            "query": query,
            "maxItems": 10,
        }

        # This is a best-effort supplementary signal, not core to the
        # report - a single attempt only (down from 2). Failure here is
        # always a safe, neutral outcome (see ReputationService /
        # TrustEngine - empty results score as NO_NEGATIVE_EVIDENCE, not
        # a penalty), so it isn't worth spending a second actor run on.
        results, _had_technical_error = self._run_search(run_input, max_retries=1, backoff_seconds=2)

        output = []

        for item in results:

            if item.get("type") == "organic":

                output.append({
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", "")
                })

        return output