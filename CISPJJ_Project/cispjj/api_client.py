import requests

class LegifranceApiClient:
    """
    A client to interact with the official Légifrance API via the PISTE platform.

    This implementation is based on common API patterns and the information available
    from the PISTE documentation portal. The user of this application will need to
    register on the PISTE platform to obtain their own `client_id` and `client_secret`
    and may need to adjust the endpoint paths and parameter names based on the
    official API documentation.
    """
    def __init__(self, client_id, client_secret):
        self.base_url = "https://api.piste.gouv.fr/dila/legifrance/v1"
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = self._get_access_token()

    def _get_access_token(self):
        """
        Authenticates to the PISTE OAuth2 endpoint to get a bearer token.
        This token is required for all subsequent API calls.
        """
        token_url = "https://oauth.piste.gouv.fr/api/oauth/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "openid"  # Scope may need to be adjusted based on API documentation
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        try:
            response = requests.post(token_url, data=data, headers=headers)
            response.raise_for_status()
            token = response.json().get("access_token")
            if not token:
                print("Authentication successful, but no access token received.")
                return None
            return token
        except requests.RequestException as e:
            print(f"Error obtaining access token: {e}")
            if e.response:
                print(f"Response body: {e.response.text}")
            return None

    def search(self, query, page=1, page_size=10):
        """
        Performs a search for legal texts on the Légifrance API.

        ASSUMPTION: The API has a `/search` endpoint that accepts a query parameter `q`.
        The response is expected to be a JSON object containing a list of results.

        Example of an expected response item:
        {
            "id": "LEGIARTI000044185798",
            "title": "Article L111-1 - Code de la justice pénale des mineurs",
            "source": "code",
            "date": "2021-09-30"
        }
        """
        if not self.access_token:
            print("Cannot perform search: No access token.")
            return None

        search_url = f"{self.base_url}/search"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {
            "q": query,
            "page": page,
            "pageSize": page_size,
        }
        try:
            response = requests.get(search_url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error during API search for '{query}': {e}")
            return None

    def fetch_article_details(self, article_id):
        """
        Fetches the full content of a specific article by its ID.

        ASSUMPTION: The API has an endpoint like `/consult/getArticle` that accepts an ID.
        The response is expected to be a JSON object containing the full text.

        Example of an expected response:
        {
            "article": {
                "id": "LEGIARTI000044185798",
                "title": "Article L111-1...",
                "text": "Le présent code s'applique aux mineurs...",
                "date": "2021-09-30",
                "url": "https://www.legifrance.gouv.fr/..."
            }
        }
        """
        if not self.access_token:
            print("Cannot fetch details: No access token.")
            return None

        # The endpoint path is a guess and will likely need to be changed.
        details_url = f"{self.base_url}/consult/getArticle"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {"id": article_id}
        try:
            response = requests.get(details_url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching details for article '{article_id}': {e}")
            return None