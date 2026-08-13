import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time


class WebScraper:

    def scrape(self, url: str):

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/137.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/",
        }

        response = None

        # NOTE: (connect_timeout, read_timeout) instead of one flat
        # timeout. Most failures in testing were connect timeouts against
        # dead/blocked hosts - a short connect timeout fails those fast,
        # while a slow-but-alive site still gets a generous read window.
        max_attempts = 2
        request_timeout = (7, 15)

        def _empty_result(error_code: str):
            return {
                "title": "",
                "text": "",
                "emails": [],
                "phones": [],
                "social_links": [],
                "contact_page": None,
                "address_candidates": [],
                "error": error_code
            }

        for attempt in range(max_attempts):

            try:
                response = requests.get(
                    url,
                    headers=headers,
                    timeout=request_timeout,
                    allow_redirects=True
                )

                response.raise_for_status()
                break

            except requests.exceptions.HTTPError as e:
                # A 403/404/409/etc is a deterministic rejection, not a
                # transient failure - retrying the exact same request
                # will not produce a different result, so fail immediately
                # instead of burning 2x the timeout for nothing.
                status = e.response.status_code if e.response is not None else "?"
                print(f"Website scrape failed (HTTP {status}, not retrying): {url}")
                return _empty_result("SCRAPE_FAILED")

            except requests.exceptions.RequestException as e:

                if attempt < max_attempts - 1:
                    print(f"Retrying scrape ({attempt + 1}/{max_attempts}): {url}")
                    time.sleep(1)
                    continue

                print(f"Website scrape failed: {e}")
                return _empty_result("SCRAPE_FAILED")

        soup = BeautifulSoup(response.text, "html.parser")
        page_title = ""

        if soup.title:
            try:
                page_title = soup.title.get_text(strip=True)
            except Exception:
                page_title = ""
        contact_url = None
        email_contact_available = False

        keywords = [
            "contact",
            "contact-us",
            "support",
            "about",
            "reach-us",
            "get-in-touch",
            "company",
            "locations",
            "products",
            "product",
            "manufacturing",
            "manufacture",
            "factory",
            "plant",
            "infrastructure",
            "facilities",
            "capabilities",
        ]

        for a in soup.find_all("a", href=True):

            href = a["href"]

            link_text = a.get_text(" ", strip=True).lower()

            if any(keyword in link_text for keyword in [
                "send email",
                "email us",
                "contact seller",
                "contact via email",
                "mail us"
            ]):
                email_contact_available = True

            text = a.get_text(" ", strip=True).lower()

            blocked = [
                "buyer.indiamart.com",
                "payment-protection",
                "trustseal",
                "privacy",
                "terms",
                "login",
                "register"
            ]

            if any(b in href.lower() for b in blocked):
                continue

            if any(k in href.lower() for k in keywords) or \
            any(k in text for k in keywords):

                contact_url = urljoin(url, href)

                # Ignore invalid contact links
                if (
                    contact_url.startswith("javascript:")
                    or contact_url == "#"
                    or contact_url.startswith("mailto:")
                ):
                    contact_url = None
                    continue

                break
            

        social_links = []

        for a in soup.find_all("a", href=True):
            href = a["href"]

            blocked_social = [
                "share",
                "sharer",
                "shareArticle",
                "intent",
                "tweet",
            ]

            if any(site in href.lower() for site in [
                "linkedin.com",
                "facebook.com",
                "instagram.com",
                "twitter.com",
                "youtube.com"
            ]):

                if any(block in href.lower() for block in blocked_social):
                    continue

                social_links.append(href)

        text = soup.get_text(separator=" ", strip=True)
        if contact_url:


          try:
              response2 = requests.get(
                    contact_url,
                    headers=headers,
                    timeout=(7, 15),
                    allow_redirects=True
                )
              

              if response2.status_code == 200:

                  soup2 = BeautifulSoup(response2.text, "html.parser")

                  contact_text = soup2.get_text(
                      separator=" ",
                      strip=True
                  )

                  # Merge homepage + contact page
                  text += " " + contact_text

                  # Collect social links from contact page
                  for a in soup2.find_all("a", href=True):

                    href = a["href"]
                    link_text = a.get_text(" ", strip=True).lower()

                    if (
                        any(keyword in link_text for keyword in [
                            "send email",
                            "email us",
                            "contact seller",
                            "contact via email",
                            "mail us"
                        ])
                        and "indiamart.com" not in href.lower()
                    ):
                        email_contact_available = True

                    blocked_social = [
                        "share",
                        "sharer",
                        "shareArticle",
                        "intent",
                        "tweet",
                    ]

                    if any(site in href.lower() for site in [
                        "linkedin.com",
                        "facebook.com",
                        "instagram.com",
                        "twitter.com",
                        "youtube.com"
                    ]):

                        if any(block in href.lower() for block in blocked_social):
                            continue

                        social_links.append(href)

          except requests.exceptions.RequestException as e:
            print("Contact page scrape failed:", e)

        # Remove unwanted HTML elements
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        # HTML is used for email extraction
        html = str(soup)

        # Visible text is used for phone extraction
        page_text = soup.get_text(separator=" ", strip=True)

        if contact_url and 'response2' in locals() and response2.status_code == 200:

            for tag in soup2(["script", "style", "noscript"]):
                tag.decompose()

            html += str(soup2)

            page_text += " " + soup2.get_text(separator=" ", strip=True)

        emails = list(set(re.findall(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            html,
            re.IGNORECASE
        )))
        emails = [
            email for email in emails
            if "indiamart.com" not in email.lower()
        ]

        filtered_emails = []

        for email in emails:
            email = email.lower()

            if (
                email.endswith(".js")
                or email.endswith(".css")
                or "example" in email
                or "test" in email
            ):
                continue

            filtered_emails.append(email)

        emails = list(set(filtered_emails))

        phone_pattern = re.compile(
            r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)|(?<!\d)0\d{10}(?!\d)"
        )

        phones = list(set(phone_pattern.findall(page_text)))

        filtered_phones = []

        for phone in phones:

            digits = re.sub(r"\D", "", phone)

            # Remove country code if present
            if digits.startswith("91") and len(digits) == 12:
                digits = digits[2:]

            # Accept only valid Indian mobile numbers
            if len(digits) == 10 and digits[0] in "6789":
                filtered_phones.append(digits)

        phones = sorted(set(filtered_phones))
        phones = phones[:3]

        address_candidates = self._extract_address_candidates(page_text)

        return {
            "title": page_title,
            "text": text,
            "emails": emails,
            "phones": phones,
            "social_links": list(set(social_links)),
            "contact_page": contact_url,
            "address_candidates": address_candidates,
            "email_contact_available": email_contact_available
        }

    def _extract_address_candidates(self, page_text: str):
        """
        Best-effort extraction of address-like text blocks.

        Nothing in the pipeline previously tried to isolate an address -
        the LLM was just handed the entire page text and asked to find
        one, which is why 'Business address' is missing from almost
        every report even for suppliers with an address clearly printed
        on their site. This doesn't try to be a perfect address parser;
        it just surfaces candidate snippets so the LLM extraction step
        (and a human reviewer) has something concrete to work with.
        """

        candidates = []

        # 1) Text following common "address" labels
        keyword_pattern = re.compile(
            r"(?:Regd\.?\s*Office|Registered\s+Office|Corporate\s+Office|"
            r"Factory\s+Address|Plant\s+Address|Address)\s*[:\-]?\s*"
            r"(.{15,150}?)(?:\.\s|Phone|Email|Tel|$)",
            re.IGNORECASE
        )

        for match in keyword_pattern.finditer(page_text):
            snippet = match.group(1).strip(" ,.-")
            if len(snippet) >= 15:
                candidates.append(snippet)

        # 2) Text blocks ending in a 6-digit Indian PIN code
        pin_pattern = re.compile(r"([A-Za-z0-9,\-\./#&'\s]{10,120}\b\d{6}\b)")

        for match in pin_pattern.finditer(page_text):
            snippet = match.group(1).strip(" ,.-")
            if len(snippet) >= 15:
                candidates.append(snippet)

        # Dedupe (case-insensitive) while preserving order, cap at 3
        seen = set()
        unique_candidates = []

        for c in candidates:
            key = c.lower()
            if key in seen:
                continue

            seen.add(key)
            unique_candidates.append(c)

            if len(unique_candidates) >= 3:
                break

        return unique_candidates
