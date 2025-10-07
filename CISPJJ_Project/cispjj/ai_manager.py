import os

# The user will need to install the required packages:
# pip install google-generativeai openai anthropic
try:
    import google.generativeai as genai
except ImportError:
    genai = None
try:
    import openai
except ImportError:
    openai = None
try:
    import anthropic
except ImportError:
    anthropic = None

class AIManager:
    def __init__(self, db_manager):
        self.db_manager = db_manager

    def get_response(self, prompt):
        """
        Gets a response from the currently selected AI provider.
        """
        provider = self.db_manager.get_setting("ai_provider")

        if not provider:
            return "Veuillez d'abord sélectionner un fournisseur d'IA dans les paramètres."

        api_key = self.db_manager.get_setting(f"{provider}_api_key")

        if not api_key:
            return f"Veuillez configurer la clé API pour {provider} dans les paramètres."

        if provider == "gemini":
            return self._get_gemini_response(prompt, api_key)
        elif provider == "openai":
            return self._get_openai_response(prompt, api_key)
        elif provider == "anthropic":
            return self._get_anthropic_response(prompt, api_key)
        else:
            return "Fournisseur d'IA non supporté."

    def _get_gemini_response(self, prompt, api_key):
        if not genai:
            return "Le package 'google-generativeai' n'est pas installé. Veuillez l'installer avec 'pip install google-generativeai'."
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-pro')
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Erreur avec l'API Gemini: {e}"

    def _get_openai_response(self, prompt, api_key):
        if not openai:
            return "Le package 'openai' n'est pas installé. Veuillez l'installer avec 'pip install openai'."
        try:
            client = openai.OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Erreur avec l'API OpenAI: {e}"

    def _get_anthropic_response(self, prompt, api_key):
        if not anthropic:
            return "Le package 'anthropic' n'est pas installé. Veuillez l'installer avec 'pip install anthropic'."
        try:
            client = anthropic.Anthropic(api_key=api_key)
            message = client.messages.create(
                model="claude-2.1",
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )
            return message.content[0].text
        except Exception as e:
            return f"Erreur avec l'API Anthropic: {e}"