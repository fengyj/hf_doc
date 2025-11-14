"""Document processing pipeline using LangGraph."""

import asyncio
from pathlib import Path
from typing import Annotated, Dict, List, Optional, TypedDict

import yaml
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from .config import Config
from .converter import convert_mdx_to_md
from .resource_downloader import ResourceDownloader
from .translator import translate_document


class DocumentState(TypedDict):
    """State for document processing pipeline."""
    
    filename: str
    source_path: str
    content: str
    en_content: str
    zh_content: str
    en_path: Optional[str]
    zh_path: Optional[str]
    downloaded_resources: Dict[str, str]
    error: Optional[str]
    messages: Annotated[list, add_messages]


class DocumentPipeline:
    """Pipeline for processing documents through download, conversion, and translation."""
    
    def __init__(self, config: Config, step: str = 'all'):
        """Initialize the document pipeline.
        
        Args:
            config: Configuration object
            step: Which step to run ('all', 'download', 'convert', 'translate')
        """
        self.config = config
        self.step = step
        self.config.ensure_directories()
        self.downloader = ResourceDownloader(config)
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph processing pipeline.
        
        Returns:
            Compiled StateGraph
        """
        # Create workflow
        workflow = StateGraph(DocumentState)
        
        # Add nodes
        workflow.add_node("load_document", self._load_document)
        workflow.add_node("download_resources", self._download_resources)
        workflow.add_node("convert_to_md", self._convert_to_md)
        workflow.add_node("translate_to_chinese", self._translate_to_chinese)
        
        # Add edges based on step
        workflow.set_entry_point("load_document")
        
        if self.step == 'all':
            # Full pipeline
            workflow.add_edge("load_document", "download_resources")
            workflow.add_edge("download_resources", "convert_to_md")
            workflow.add_edge("convert_to_md", "translate_to_chinese")
            workflow.add_edge("translate_to_chinese", END)
        elif self.step == 'download':
            # Only download resources
            workflow.add_edge("load_document", "download_resources")
            workflow.add_edge("download_resources", END)
        elif self.step == 'convert':
            # Only convert MDX to MD (no resource download)
            workflow.add_edge("load_document", "convert_to_md")
            workflow.add_edge("convert_to_md", END)
        elif self.step == 'translate':
            # Only translate (assumes MD already exists)
            workflow.add_edge("load_document", "translate_to_chinese")
            workflow.add_edge("translate_to_chinese", END)
        
        return workflow.compile()
    
    async def _load_document(self, state: DocumentState) -> DocumentState:
        """Load document from source.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with content loaded
        """
        try:
            source_path = Path(state["source_path"])
            if not source_path.exists():
                raise FileNotFoundError(f"Document not found: {source_path}")

            if self.step == 'translate':
                content = source_path.read_text(encoding='utf-8')
                print(f"\n📄 Loaded EN document: {state['filename']}")
                return {
                    **state,
                    "en_content": content,
                    "en_path": str(source_path),
                    "messages": state["messages"] + [f"Loaded EN document {state['filename']}"]
                }

            content = source_path.read_text(encoding='utf-8')
            print(f"\n📄 Loaded document: {state['filename']}")

            return {
                **state,
                "content": content,
                "messages": state["messages"] + [f"Loaded {state['filename']}"]
            }
        except Exception as e:
            print(f"✗ Error loading document: {e}")
            return {**state, "error": str(e)}
    
    async def _download_resources(self, state: DocumentState) -> DocumentState:
        """Download resources from document.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with downloaded resources tracked
        """
        try:
            if state.get("error"):
                return state
            
            # Skip if not needed for this step
            if self.step == 'translate':
                return {
                    **state,
                    "messages": state["messages"] + ["Skipped resource download"]
                }
            
            url_mapping = await self.downloader.download_resources(state["content"])

            merged = dict(state.get("downloaded_resources", {}))
            merged.update(url_mapping)
            message = f"Downloaded {len(url_mapping)} resource(s)"
            if not url_mapping:
                message = "No resources to download"

            return {
                **state,
                "downloaded_resources": merged,
                "messages": state["messages"] + [message]
            }
        except Exception as e:
            print(f"✗ Error downloading resources: {e}")
            return {**state, "error": str(e)}
    
    async def _convert_to_md(self, state: DocumentState) -> DocumentState:
        """Convert MDX to Markdown.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with converted English content
        """
        try:
            if state.get("error"):
                return state
            
            # Skip if only downloading
            if self.step == 'download':
                return {
                    **state,
                    "messages": state["messages"] + ["Skipped MDX conversion"]
                }
            
            # Rewrite URLs before conversion to ensure MD has local links
            # For convert step, build mapping directly from content without downloading
            url_mapping = state.get("downloaded_resources", {})
            if not url_mapping and self.step == 'convert':
                # Build mapping from content for URL rewriting without actual download
                url_mapping = self.downloader.build_mapping_from_content(state["content"])
            
            rewritten = self.downloader.rewrite_urls(state["content"], url_mapping)
            en_content = await convert_mdx_to_md(rewritten, self.config)
            en_path = str(self.config.paths.en_dir / f"{state['filename']}.md")
            en_path_obj = Path(en_path)
            en_path_obj.parent.mkdir(parents=True, exist_ok=True)
            en_path_obj.write_text(en_content, encoding='utf-8')
            print(f"  ✓ Saved EN: {en_path_obj}")
            
            return {
                **state,
                "content": rewritten,
                "en_content": en_content,
                "en_path": en_path,
                "messages": state["messages"] + ["Converted to Markdown"]
            }
        except Exception as e:
            print(f"✗ Error converting MDX: {e}")
            return {**state, "error": str(e)}
    
    async def _translate_to_chinese(self, state: DocumentState) -> DocumentState:
        """Translate document to Chinese.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with Chinese content
        """
        try:
            if state.get("error"):
                return state
            
            # Skip if not translating
            if self.step in ['download', 'convert']:
                return {
                    **state,
                    "messages": state["messages"] + ["Skipped translation"]
                }
            
            # Ensure we have English content, load from disk if necessary
            en_content = state.get("en_content")
            en_path = state.get("en_path")

            if not en_content:
                if not en_path:
                    en_path = str(self.config.paths.en_dir / f"{state['filename']}.md")
                en_file = Path(en_path)
                if not en_file.exists():
                    raise FileNotFoundError(f"English document not found for translation: {en_file}")
                en_content = en_file.read_text(encoding='utf-8')
                state = {**state, "en_content": en_content, "en_path": str(en_file)}

            zh_content = await translate_document(en_content, self.config)
            zh_path = str(self.config.paths.zh_dir / f"{state['filename']}.md")
            zh_path_obj = Path(zh_path)
            zh_path_obj.parent.mkdir(parents=True, exist_ok=True)
            zh_path_obj.write_text(zh_content, encoding='utf-8')
            print(f"  ✓ Saved ZH: {zh_path_obj}")
            
            return {
                **state,
                "zh_content": zh_content,
                "zh_path": zh_path,
                "messages": state["messages"] + ["Translated to Chinese"]
            }
        except Exception as e:
            print(f"✗ Error translating document: {e}")
            return {**state, "error": str(e)}
    
    async def generate_en_toc(self):
        """Generate English table of contents document."""
        try:
            toctree_path = self.config.paths.source_dir / "_toctree.yml"
            with open(toctree_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            site_base_url = self.config.paths.site_base_path.rstrip('/')
            cover_url = f"{site_base_url}/assets/lerobot_logo_cover.png"
            
            front_matter = """---
title: "Hugging Face LeRobot Official Documents"
---

"""
            
            content = f"""# Hugging Face LeRobot Official Documents

![cover]({cover_url})

All documentation content is sourced from the official LeRobot GitHub repository at https://huggingface.co/docs/lerobot/index.

## Table of Contents

"""
            
            for section in data:
                content += f"## {section['title']}\n\n"
                for item in section['sections']:
                    link = f"{site_base_url}/en/{item['local']}"
                    content += f"- [{item['title']}]({link})\n"
                content += "\n"
            
            en_path = self.config.paths.output_base_dir / "en.md"
            en_path.write_text(front_matter + content, encoding='utf-8')
            print(f"✓ Generated EN TOC: {en_path}")
            
        except Exception as e:
            print(f"✗ Error generating EN TOC: {e}")
            raise
    
    async def generate_zh_toc(self):
        """Generate Chinese table of contents document."""
        try:
            en_path = self.config.paths.output_base_dir / "en.md"
            if not en_path.exists():
                raise FileNotFoundError(f"EN TOC not found: {en_path}")
            
            en_content = en_path.read_text(encoding='utf-8')
            en_content = en_content.replace("/lerobot/en/", "/lerobot/zh/")
            zh_content = await translate_document(en_content, self.config)
            
            zh_path = self.config.paths.output_base_dir / "zh.md"
            zh_path.write_text(zh_content, encoding='utf-8')
            print(f"✓ Generated ZH TOC: {zh_path}")
            
        except Exception as e:
            print(f"✗ Error generating ZH TOC: {e}")
            raise
    
    async def process_document(self, filename: str, source_path: str) -> DocumentState:
        """Process a single document through the pipeline.
        
        Args:
            filename: Name of the document (without extension)
            source_path: Full path to the source MDX file
            
        Returns:
            Final state after processing
        """
        initial_state: DocumentState = {
            "filename": filename,
            "source_path": source_path,
            "content": "",
            "en_content": "",
            "zh_content": "",
            "en_path": None,
            "zh_path": None,
            "downloaded_resources": {},
            "error": None,
            "messages": []
        }
        
        print(f"\n{'='*60}")
        print(f"Processing: {filename}")
        print(f"{'='*60}")
        
        result = await self.graph.ainvoke(initial_state)
        
        if result.get("error"):
            print(f"\n❌ Failed to process {filename}: {result['error']}")
        else:
            print(f"\n✅ Successfully processed {filename}")
        
        return result
    
    async def process_documents(self, filenames: Optional[List[str]] = None) -> List[DocumentState]:
        """Process multiple documents.
        
        Args:
            filenames: List of document names (without .mdx extension). If None, process all.
            
        Returns:
            List of final states for each document
        """
        if self.step == 'translate':
            input_dir = self.config.paths.en_dir
            extension = '.md'
        else:
            input_dir = self.config.paths.source_dir
            extension = '.mdx'
        
        # Get list of files to process
        if filenames:
            selected_files = []
            for name in filenames:
                normalized = name
                if normalized.endswith(extension):
                    normalized = normalized[: -len(extension)]
                candidate = input_dir / f"{normalized}{extension}"
                if candidate.exists():
                    selected_files.append((normalized, candidate))
                else:
                    print(f"⚠️  Warning: File not found: {candidate}")
        else:
            selected_files = sorted((f.stem, f) for f in input_dir.glob(f"*{extension}"))
        
        if not selected_files:
            print(f"No files with extension {extension} found to process in {input_dir}")
            return []
        
        step_desc = {
            'all': 'full pipeline',
            'download': 'resource download',
            'convert': 'MDX to MD conversion',
            'translate': 'translation'
        }
        print(f"\n🚀 Starting {step_desc.get(self.step, self.step)} for {len(selected_files)} document(s)")
        
        # Process documents sequentially to avoid overwhelming the API
        results = []
        for filename, source_path in selected_files:
            result = await self.process_document(filename, str(source_path))
            results.append(result)
            
            # Small delay between documents to be nice to the API
            await asyncio.sleep(1)
        
        # Summary
        successful = sum(1 for r in results if not r.get("error"))
        failed = len(results) - successful
        
        print(f"\n{'='*60}")
        print(f"Pipeline Summary")
        print(f"{'='*60}")
        print(f"Total: {len(results)} | Success: {successful} | Failed: {failed}")
        
        if failed > 0:
            print(f"\nFailed documents:")
            for r in results:
                if r.get("error"):
                    print(f"  - {r['filename']}: {r['error']}")
        
        # Generate TOC documents if applicable
        if self.step in ['all', 'convert']:
            await self.generate_en_toc()
        if self.step in ['all', 'translate']:
            await self.generate_zh_toc()
        
        return results


async def run_pipeline(config: Config, filenames: Optional[List[str]] = None, step: str = 'all') -> List[DocumentState]:
    """Run the document processing pipeline.
    
    Args:
        config: Configuration object
        filenames: Optional list of specific files to process
        step: Which step to run ('all', 'download', 'convert', 'translate')
        
    Returns:
        List of processing results
    """
    pipeline = DocumentPipeline(config, step=step)
    return await pipeline.process_documents(filenames)
