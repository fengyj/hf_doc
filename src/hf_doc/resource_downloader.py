"""Resource downloader for Hugging Face documentation assets."""

import asyncio
import re
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse

import httpx

from .config import Config


class ResourceDownloader:
    """Download and manage external resources (images, videos) from documents."""

    HF_DATASET_PREFIX = "https://huggingface.co/datasets/huggingface/documentation-images"

    # Pattern to match HuggingFace documentation image/video URLs
    HF_RESOURCE_PATTERN = re.compile(
        r'https://huggingface\.co/datasets/huggingface/documentation-images/resolve/[^\s\)\]"\']+',
        re.IGNORECASE
    )
    
    def __init__(self, config: Config):
        """Initialize the resource downloader.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.output_base_dir = config.paths.output_base_dir
        self.site_base_path = self._normalize_base_path(config.paths.site_base_path)
        self.timeout = config.processing.timeout
        self.downloaded_resources: Dict[str, str] = {}  # URL -> local path mapping

    @staticmethod
    def _normalize_base_path(site_base_path: str) -> str:
        """Normalize the configured site base path for URL rewriting."""
        if not site_base_path:
            return ""
        if site_base_path != "/" and site_base_path.endswith("/"):
            return site_base_path.rstrip("/")
        return site_base_path

    def _compose_public_url(self, relative_str: str) -> str:
        """Compose a public URL using the configured site base path."""
        relative_str = relative_str.strip("/")
        if not relative_str:
            return self.site_base_path or ""
        if self.site_base_path in ("", "."):
            return relative_str
        if self.site_base_path == "/":
            return f"/{relative_str}"
        return f"{self.site_base_path}/{relative_str}".replace("//", "/")

    def _relative_asset_path(self, url: str) -> str:
        """Extract the relative path within the assets directory for a dataset URL."""
        if url.startswith(self.HF_DATASET_PREFIX):
            match = re.search(r'documentation-images/(.+)$', url)
            if match:
                # Remove query parameters from the path
                path_part = match.group(1).split('?')[0]
                return f"assets/{path_part}"
            parsed = urlparse(url)
            # Remove query parameters from filename
            filename = Path(parsed.path).name.split('?')[0]
            return f"assets/{filename}"
        parsed = urlparse(url)
        # Remove query parameters from filename
        filename = Path(parsed.path).name.split('?')[0] or 'resource'
        domain = parsed.netloc.replace(':', '_').replace('/', '_')
        return f"assets/{domain}/{filename}" if domain else f"assets/{filename}"

    def _to_public_url(self, stored_path: str) -> str:
        """Convert a stored local path or relative path to the public URL."""
        path_obj = Path(stored_path)
        try:
            relative_path = path_obj.relative_to(self.output_base_dir)
            return self._compose_public_url(relative_path.as_posix())
        except ValueError:
            stored_str = str(stored_path)
            if stored_str.startswith(self.site_base_path) or stored_str.startswith("http"):
                return stored_str
            return self._compose_public_url(stored_str)

    def _map_url_to_local_path(self, url: str) -> Path:
        """Map a remote URL to a deterministic local asset path."""
        relative = self._relative_asset_path(url)
        return self.output_base_dir / relative
        
    async def download_resource(self, url: str, client: httpx.AsyncClient) -> Tuple[str, str]:
        """Download a single resource from URL.
        
        Args:
            url: URL of the resource to download
            client: httpx AsyncClient instance
            
        Returns:
            Tuple of (original_url, local_path)
        """
        try:
            local_path = self._map_url_to_local_path(url)
            
            # Ensure directory exists
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Check if already downloaded
            if local_path.exists():
                print(f"  ✓ Already exists: {local_path.name}")
                return url, str(local_path)
            
            # Download the resource
            print(f"  ⬇ Downloading: {url}")
            response = await client.get(url, follow_redirects=True)
            response.raise_for_status()
            
            # Save to file
            local_path.write_bytes(response.content)
            print(f"  ✓ Downloaded: {local_path.name}")
            
            return url, str(local_path)
            
        except Exception as e:
            print(f"  ✗ Error downloading {url}: {e}")
            return url, ""
    
    async def download_all_resources(self, content: str) -> Dict[str, str]:
        """Download all resources found in the document content.
        
        Args:
            content: Document content with URLs
            
        Returns:
            Dictionary mapping original URLs to local paths
        """
        # Find all resource URLs with the allowed prefix only
        hf_urls = {
            url for url in self.HF_RESOURCE_PATTERN.findall(content)
            if url.lower().startswith(self.HF_DATASET_PREFIX)
        }

        all_urls = hf_urls
        
        if not all_urls:
            print("  No resources found to download")
            return {}
        
        print(f"  Found {len(all_urls)} resource(s) to download")
        
        # Download all resources concurrently
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [self.download_resource(url, client) for url in all_urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Build mapping of successful downloads
        url_mapping = {}
        for result in results:
            if isinstance(result, Exception):
                print(f"  ✗ Download failed: {result}")
                continue
            url, local_path = result
            if local_path:
                url_mapping[url] = local_path
        
        self.downloaded_resources.update(url_mapping)
        return url_mapping
    
    def build_mapping_from_content(self, content: str) -> Dict[str, str]:
        """Build a URL→local-path mapping directly from document content."""
        urls = {
            url for url in self.HF_RESOURCE_PATTERN.findall(content)
            if url.lower().startswith(self.HF_DATASET_PREFIX)
        }
        return {url: self._compose_public_url(self._relative_asset_path(url)) for url in urls}

    def rewrite_urls(self, content: str, url_mapping: Optional[Dict[str, str]] = None) -> str:
        """Rewrite URLs in content to point to local paths.
        
        Args:
            content: Document content
            url_mapping: Dictionary mapping original URLs to local paths
            
        Returns:
            Content with rewritten URLs
        """
        mapping = url_mapping or self.build_mapping_from_content(content)

        if not mapping:
            return content

        modified_content = content
        
        for original_url, stored_path in mapping.items():
            new_url = self._to_public_url(stored_path)
            modified_content = modified_content.replace(original_url, new_url)
        
        return modified_content
    
    async def download_resources(self, content: str) -> Dict[str, str]:
        """Download resources without modifying the document content.
        
        Args:
            content: Document content containing resource URLs
            
        Returns:
            Dictionary mapping original URLs to downloaded local paths
        """
        print("\n📥 Downloading resources...")
        return await self.download_all_resources(content)
