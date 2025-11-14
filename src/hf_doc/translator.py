"""Document translator for translating English Markdown to Chinese."""

from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from .config import Config


class DocumentTranslator:
    """Translate English Markdown documents to Chinese."""
    
    def __init__(self, config: Config):
        """Initialize the document translator.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.llm = self._create_llm()
        self.system_prompt = self._load_system_prompt()
    
    def _create_llm(self) -> ChatOpenAI:
        """Create LangChain LLM instance.
        
        Returns:
            ChatOpenAI instance configured with API settings
        """
        return ChatOpenAI(
            model=self.config.llm.model,
            base_url=self.config.llm.base_url,
            api_key=self.config.llm.api_key,
            temperature=self.config.llm.temperature,
            max_tokens=self.config.llm.max_tokens,
        )
    
    def _load_system_prompt(self) -> str:
        """Load system prompt from translate_prompt.md.
        
        Returns:
            System prompt content
        """
        prompt_file = Path("translate_prompt.md")
        if not prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
        
        return prompt_file.read_text(encoding='utf-8').strip()
    
    async def translate(self, markdown_content: str) -> str:
        """Translate English Markdown to Chinese.
        
        Args:
            markdown_content: English Markdown content
            
        Returns:
            Chinese Markdown content
        """
        print("\n🌐 Translating to Chinese...")
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=markdown_content)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            chinese_content = response.content.strip()
            
            # Remove markdown code fences if present
            if chinese_content.startswith('```markdown'):
                chinese_content = chinese_content[len('```markdown'):].strip()
            elif chinese_content.startswith('```md'):
                chinese_content = chinese_content[len('```md'):].strip()
            elif chinese_content.startswith('```'):
                chinese_content = chinese_content[3:].strip()
            
            if chinese_content.endswith('```'):
                chinese_content = chinese_content[:-3].strip()
            
            print("✓ Translation complete")
            return chinese_content
            
        except Exception as e:
            print(f"✗ Error during translation: {e}")
            raise


async def translate_document(content: str, config: Config) -> str:
    """Convenience function to translate document to Chinese.
    
    Args:
        content: English Markdown content
        config: Configuration object
        
    Returns:
        Chinese Markdown content
    """
    translator = DocumentTranslator(config)
    return await translator.translate(content)
