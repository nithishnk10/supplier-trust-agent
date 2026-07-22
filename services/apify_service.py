from apify_client import ApifyClient
from config import APIFY_API_TOKEN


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

    def search_company(self, company_name: str):

        run_input = {
            "query": f"{company_name} official website",
            "maxItems": 10,
        }

        run = self.client.actor(
            "searchapi/google-search-scraper"
        ).call(run_input=run_input)

        dataset = self.client.dataset(run.default_dataset_id)

        results = list(dataset.iterate_items())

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
            return None

        primary = organic_results[0]

        return {
            "company": company_name,
            "website": primary["website"],
            "domain": primary["domain"],
            "title": primary["title"],
            "snippet": primary["snippet"],

            # NEW
            "sources": organic_results
        }
    
    def search_reputation(self, company_name: str):

      query = (
          f"{company_name} reviews OR fraud OR lawsuit "
          f"OR scam OR bankruptcy OR sanctions"
      )

      run_input = {
          "query": query,
          "maxItems": 10,
      }

      run = self.client.actor(
          "searchapi/google-search-scraper"
      ).call(run_input=run_input)

      dataset = self.client.dataset(run.default_dataset_id)

      results = []

      for item in dataset.iterate_items():

          if item.get("type") == "organic":

              results.append({
                  "title": item.get("title", ""),
                  "snippet": item.get("snippet", ""),
                  "link": item.get("link", "")
              })

      return results