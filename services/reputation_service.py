from services.apify_service import ApifyService


class ReputationService:

    def __init__(self):
        self.apify = ApifyService()

    def get_reputation(self, company_name: str):

        results = self.apify.search_reputation(company_name)

        if not results:
            return {
                "text": "",
                "sources": []
            }

        snippets = []
        sources = []

        for item in results:

            title = item.get("title", "")
            snippet = item.get("snippet", "")
            link = item.get("link", "")

            snippets.append(f"{title}\n{snippet}")

            if link:
                sources.append(link)

        return {
            "text": "\n\n".join(snippets),
            "sources": sources
        }