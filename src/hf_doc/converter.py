"""MDX to Markdown converter using LLM."""

from datetime import datetime
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from .config import Config


class MDXConverter:
    """Convert MDX documents to standard Markdown using LLM."""
    
    def __init__(self, config: Config):
        """Initialize the MDX converter.
        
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
        """Load system prompt from mdx_convert_prompt.md.
        
        Returns:
            System prompt content
        """
        prompt_file = Path("mdx_convert_prompt.md")
        if not prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
        
        return prompt_file.read_text(encoding='utf-8').strip()
    
    async def convert(self, mdx_content: str) -> str:
        """Convert MDX content to Markdown.
        
        Args:
            mdx_content: MDX document content
            
        Returns:
            Converted Markdown content
        """
        print("\n🔄 Converting MDX to Markdown...")
        
        # Replace current time placeholder in system prompt
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S +0800")
        processed_prompt = self.system_prompt.replace("{current_time}", current_time)
        
        messages = [
            SystemMessage(content=processed_prompt),
            HumanMessage(content=mdx_content)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            markdown_content = response.content.strip()
            
            # Remove markdown code fences if present
            if markdown_content.startswith('```markdown'):
                markdown_content = markdown_content[len('```markdown'):].strip()
            elif markdown_content.startswith('```md'):
                markdown_content = markdown_content[len('```md'):].strip()
            elif markdown_content.startswith('```'):
                markdown_content = markdown_content[3:].strip()
            
            if markdown_content.endswith('```'):
                markdown_content = markdown_content[:-3].strip()
            
            print("✓ MDX to Markdown conversion complete")
            return markdown_content
            
        except Exception as e:
            print(f"✗ Error during MDX conversion: {e}")
            raise


async def convert_mdx_to_md(content: str, config: Config) -> str:
    """Convenience function to convert MDX to Markdown.
    
    Args:
        content: MDX content
        config: Configuration object
        
    Returns:
        Markdown content
    """
    converter = MDXConverter(config)
    return await converter.convert(content)
