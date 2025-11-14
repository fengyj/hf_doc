"""Test script to verify system components without API calls."""

import asyncio
from pathlib import Path

from hf_doc import Config, ResourceDownloader


async def test_config():
    """Test configuration loading."""
    print("=" * 60)
    print("Testing Configuration")
    print("=" * 60)
    
    try:
        config = Config.load_from_yaml("config.yaml")
        print("✓ Config loaded successfully")
        print(f"  Model: {config.llm.model}")
        print(f"  Base URL: {config.llm.base_url}")
        print(f"  Source Dir: {config.paths.source_dir}")
        print(f"  Output Dir: {config.paths.output_base_dir}")
        print(f"  Site Base Path: {config.paths.site_base_path}")
        return True
    except Exception as e:
        print(f"✗ Config loading failed: {e}")
        return False


async def test_resource_pattern():
    """Test resource URL detection patterns."""
    print("\n" + "=" * 60)
    print("Testing Resource URL Detection")
    print("=" * 60)
    
    test_content = """
    <img src="https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/lerobot/lerobot-logo-thumbnail.png" />
    ![image](https://example.com/image.png)
    <video src="https://example.com/video.mp4"></video>
    """
    
    config = Config.load_from_yaml("config.yaml")
    downloader = ResourceDownloader(config)
    
    hf_urls = downloader.HF_RESOURCE_PATTERN.findall(test_content)
    allowed_urls = {
        url for url in hf_urls
        if url.lower().startswith(downloader.HF_DATASET_PREFIX)
    }

    print(f"\nFound HuggingFace URLs: {len(hf_urls)}")
    for url in hf_urls:
        print(f"  - {url}")

    print(f"\nAllowed dataset URLs: {len(allowed_urls)}")
    for url in allowed_urls:
        print(f"  - {url}")

    assert "example.com" not in "".join(hf_urls)
    print("\n✓ Only documentation-images resources are considered")
    return len(allowed_urls) == len(hf_urls) == 1


async def test_url_rewriting():
    """Test URL rewriting functionality."""
    print("\n" + "=" * 60)
    print("Testing URL Rewriting")
    print("=" * 60)
    
    config = Config.load_from_yaml("config.yaml")
    downloader = ResourceDownloader(config)
    
    original_url = "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/lerobot/lerobot-logo-thumbnail.png"
    local_path = "translated/lerobot/assets/resolve/main/lerobot/lerobot-logo-thumbnail.png"
    
    url_mapping = {original_url: local_path}
    
    test_content = f'<img src="{original_url}" />'
    print(f"\nOriginal content:\n{test_content}")
    
    rewritten = downloader.rewrite_urls(test_content, url_mapping)
    print(f"\nRewritten content:\n{rewritten}")

    try:
        relative_str = Path(local_path).relative_to(config.paths.output_base_dir).as_posix()
    except ValueError:
        relative_str = Path(local_path).name

    base = downloader._normalize_base_path(config.paths.site_base_path)
    if not relative_str:
        expected_url = base or ""
    elif base in ("", "."):
        expected_url = relative_str
    elif base == "/":
        expected_url = f"/{relative_str}"
    else:
        expected_url = f"{base}/{relative_str}"

    if original_url not in rewritten and expected_url in rewritten:
        print("✓ URL rewriting successful")
        return True
    else:
        print("✗ URL rewriting failed")
        return False


async def test_file_discovery():
    """Test MDX file discovery."""
    print("\n" + "=" * 60)
    print("Testing File Discovery")
    print("=" * 60)
    
    config = Config.load_from_yaml("config.yaml")
    source_dir = config.paths.source_dir
    
    if not source_dir.exists():
        print(f"✗ Source directory not found: {source_dir}")
        return False
    
    mdx_files = list(source_dir.glob("*.mdx"))
    print(f"\n✓ Found {len(mdx_files)} MDX files in {source_dir}")
    
    # Show first 10 files
    for i, f in enumerate(mdx_files[:10], 1):
        print(f"  {i}. {f.name}")
    
    if len(mdx_files) > 10:
        print(f"  ... and {len(mdx_files) - 10} more")
    
    return len(mdx_files) > 0


async def test_directory_structure():
    """Test output directory creation."""
    print("\n" + "=" * 60)
    print("Testing Directory Structure")
    print("=" * 60)
    
    config = Config.load_from_yaml("config.yaml")
    config.ensure_directories()
    
    dirs_to_check = [
        config.paths.output_base_dir,
        config.paths.en_dir,
        config.paths.zh_dir,
    ]
    
    all_exist = True
    for d in dirs_to_check:
        if d.exists():
            print(f"  ✓ {d}")
        else:
            print(f"  ✗ {d} (not created)")
            all_exist = False
    
    if all_exist:
        print("\n✓ All directories created successfully")
    
    return all_exist


async def test_prompt_files():
    """Test prompt file existence."""
    print("\n" + "=" * 60)
    print("Testing Prompt Files")
    print("=" * 60)
    
    files = [
        "mdx_convert_prompt.md",
        "translate_prompt.md"
    ]
    
    all_exist = True
    for f in files:
        path = Path(f)
        if path.exists():
            content = path.read_text(encoding='utf-8')
            print(f"  ✓ {f} ({len(content)} chars)")
        else:
            print(f"  ✗ {f} (not found)")
            all_exist = False
    
    return all_exist


async def main():
    """Run all tests."""
    print("\n🧪 Running System Component Tests\n")
    
    tests = [
        ("Configuration", test_config),
        ("Resource Pattern", test_resource_pattern),
        ("URL Rewriting", test_url_rewriting),
        ("File Discovery", test_file_discovery),
        ("Directory Structure", test_directory_structure),
        ("Prompt Files", test_prompt_files),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ Test '{name}' failed with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
