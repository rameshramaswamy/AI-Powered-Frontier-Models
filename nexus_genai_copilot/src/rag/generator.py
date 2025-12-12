from openai import OpenAI, APIConnectionError
from nexus_genai_copilot.src.core.config import settings
import logging
import asyncio

logger = logging.getLogger(__name__)

class StreamingGenerator:
    def __init__(self):
        self.base_url = f"http://{settings.VLLM_HOST}:{settings.VLLM_PORT}/v1"
        self.api_key = "EMPTY"
        self.model = "meta-llama/Meta-Llama-3-8B-Instruct" 
        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    async def generate_stream(self, query: str, context: list[str], history: list[dict]):
        """
        Yields text chunks as they are generated (Server-Sent Events compatible).
        """
        # 0. Mock Stream (for Dev)
        if settings.USE_MOCK_LLM:
            mock_text = "**[MOCK STREAM]** Based on your manual...\n"
            for word in mock_text.split(" "):
                yield word + " "
                await asyncio.sleep(0.05) # Simulate typing
            return

        # 1. Build Prompts (Same logic as before)
        context_str = "\n\n---\n\n".join(context)
        history_str = ""
        for turn in history:
            history_str += f"User: {turn['user']}\nAI: {turn['ai']}\n"

        system_prompt = "You are a Restaurant Copilot. Answer using the Context."
        user_prompt = f"Context:\n{context_str}\n\nHistory:\n{history_str}\nQuestion: {query}"

        try:
            # 2. Call LLM with stream=True
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=512,
                stream=True # OPTIMIZATION: Enable Streaming
            )

            # 3. Yield chunks
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"Stream Error: {e}")
            yield "Error: AI connection interrupted."