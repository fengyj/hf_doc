"""HuggingFace LeRobot Document Translation System.

A comprehensive system for translating LeRobot documentation from MDX to Markdown
and from English to Chinese, with automatic resource downloading and URL rewriting.
"""

__version__ = "0.1.0"

from .config import Config, load_config
from .converter import MDXConverter, convert_mdx_to_md
from .resource_downloader import ResourceDownloader
from .translator import DocumentTranslator, translate_document
from .pipeline import DocumentPipeline, run_pipeline

__all__ = [
    "Config",
    "load_config",
    "MDXConverter",
    "convert_mdx_to_md",
    "ResourceDownloader",
    "DocumentTranslator",
    "translate_document",
    "DocumentPipeline",
    "run_pipeline",
]
