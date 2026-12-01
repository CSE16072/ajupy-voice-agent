import unittest

from knowledge import retrieve_knowledge, build_context, get_voice_knowledge_prompt


class AJUPYKnowledgeTests(unittest.TestCase):
    def test_general_services_returns_service_list(self):
        results = retrieve_knowledge("What services does AJUPY provide?")
        self.assertGreaterEqual(len(results), 10)

    def test_chatbot_pricing_is_retrieved(self):
        context, sources = build_context("What is the price of an AI chatbot?")
        self.assertIn("AI Chatbot & Virtual Assistant", context)
        self.assertTrue(sources)

    def test_healthcare_service_is_retrieved(self):
        results = retrieve_knowledge("Does AJUPY provide healthcare AI?")
        self.assertTrue(any("Healthcare AI" in item["title"] for item in results))

    def test_voice_prompt_contains_company_knowledge(self):
        prompt = get_voice_knowledge_prompt()
        self.assertIn("AJUPY AI", prompt)
        self.assertIn("AI Voice Agents", prompt)
        self.assertIn("info@ajupy.com", prompt)


if __name__ == "__main__":
    unittest.main()
