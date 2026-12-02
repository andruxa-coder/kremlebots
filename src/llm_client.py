from openai import OpenAI, OpenAIError
from pydantic import ValidationError


class LLM:
    def __init__(self, api_key: str, base_model: str, providers: list[str] = []):
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )
        self.model = base_model
        self.providers = providers


    def generate(self, system_prompt: str, prompt: str) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                extra_body={
                    "provider": {
                        "require_parameters": True,
                        "order": self.providers,
                        "allow_fallbacks": False
                    }
                }
            )
            return response.choices[0].message.content

        except OpenAIError as error:
            raise "OpenAIError: " + error


    def generate_with_schema(self, system_prompt: str, prompt: str, Schema):
        try:
            completion = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                response_format=Schema,
                extra_body={
                    "provider": {
                        "require_parameters": True,
                        "order": ["OpenAI", "Azure"],
                        "allow_fallbacks": False
                    }
                }
            )
            data = completion.choices[0].message.parsed
            return Schema.model_validate_json(data)

        except OpenAIError as error:
            raise "OpenAIError: " + error
        except ValidationError as error:
            raise "ValidationError: " + error