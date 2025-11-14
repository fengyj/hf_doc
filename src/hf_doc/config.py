"""Configuration management module for the document translation system."""

import os
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator


class LLMConfig(BaseModel):
    """LLM configuration."""
    
    model: str = Field(default="qwen-turbo", description="Model name")
    base_url: Optional[str] = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="Base URL for the API"
    )
    api_key_env: str = Field(default="QWEN_API_KEY", description="Environment variable name for API key")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="Temperature for generation")
    max_tokens: int = Field(default=16000, gt=0, description="Maximum tokens for generation")
    
    @property
    def api_key(self) -> str:
        """Get API key from environment variable."""
        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise ValueError(f"API key not found in environment variable: {self.api_key_env}")
        return api_key


class PathsConfig(BaseModel):
    """Paths configuration."""
    
    source_dir: Path = Field(default=Path("hf_source/docs/source"), description="Source directory for MDX files")
    output_base_dir: Path = Field(default=Path("translated/lerobot"), description="Base output directory")
    site_base_path: str = Field(default="/lerobot", description="Site base path prefix for asset URLs in documents")
    
    @field_validator('source_dir', 'output_base_dir', mode='before')
    @classmethod
    def resolve_path(cls, v):
        """Resolve path to absolute path."""
        if isinstance(v, str):
            v = Path(v)
        return v
    
    @property
    def en_dir(self) -> Path:
        """English output directory."""
        return self.output_base_dir / "en"
    
    @property
    def zh_dir(self) -> Path:
        """Chinese output directory."""
        return self.output_base_dir / "zh"


class ProcessingConfig(BaseModel):
    """Processing configuration."""
    
    batch_size: int = Field(default=5, gt=0, description="Batch size for processing documents")
    timeout: int = Field(default=120, gt=0, description="Timeout in seconds for HTTP requests")


class Config(BaseModel):
    """Main configuration class."""
    
    llm: LLMConfig = Field(default_factory=LLMConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    processing: ProcessingConfig = Field(default_factory=ProcessingConfig)
    
    @classmethod
    def load_from_yaml(cls, config_path: str | Path = "config.yaml") -> "Config":
        """Load configuration from YAML file.
        
        Args:
            config_path: Path to the configuration YAML file
            
        Returns:
            Config object
        """
        config_path = Path(config_path)
        if not config_path.exists():
            print(f"Config file {config_path} not found, using default configuration")
            return cls()
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
        
        # Restructure flat config to nested structure
        restructured = {
            'llm': {
                'model': config_dict.get('model'),
                'base_url': config_dict.get('base_url'),
                'api_key_env': config_dict.get('api_key_env'),
                'temperature': config_dict.get('temperature'),
                'max_tokens': config_dict.get('max_tokens'),
            },
            'paths': {
                'source_dir': config_dict.get('source_dir'),
                'output_base_dir': config_dict.get('output_base_dir'),
                'site_base_path': config_dict.get('site_base_path'),
            },
            'processing': {
                'batch_size': config_dict.get('batch_size'),
                'timeout': config_dict.get('timeout'),
            }
        }
        
        # Remove None values
        restructured['llm'] = {k: v for k, v in restructured['llm'].items() if v is not None}
        restructured['paths'] = {k: v for k, v in restructured['paths'].items() if v is not None}
        restructured['processing'] = {k: v for k, v in restructured['processing'].items() if v is not None}
        
        return cls(**restructured)
    
    def ensure_directories(self):
        """Ensure all necessary directories exist."""
        self.paths.output_base_dir.mkdir(parents=True, exist_ok=True)
        self.paths.en_dir.mkdir(parents=True, exist_ok=True)
        self.paths.zh_dir.mkdir(parents=True, exist_ok=True)


def load_config(config_path: str | Path = "config.yaml") -> Config:
    """Load configuration and environment variables.
    
    Args:
        config_path: Path to the configuration YAML file
        
    Returns:
        Config object with all settings loaded
    """
    # Load environment variables from .env file
    load_dotenv()
    
    # Load configuration from YAML
    config = Config.load_from_yaml(config_path)
    
    # Ensure directories exist
    config.ensure_directories()
    
    return config
