"""Main entry point for HuggingFace LeRobot document translation system."""

import argparse
import asyncio
import sys
from pathlib import Path

from hf_doc import load_config, run_pipeline


def parse_args():
    """Parse command line arguments.
    
    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="HuggingFace LeRobot Document Translation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all documents (all steps)
  python main.py
  
  # Process specific document(s)
  python main.py index
  python main.py index installation cameras
  
  # Run only resource download step
  python main.py --step download index
  
  # Run only MDX to MD conversion
  python main.py --step convert index
  
  # Run only translation step
  python main.py --step translate index
  
  # Use custom config file
  python main.py --config custom_config.yaml
  
  # Process specific document with custom config
  python main.py --config custom_config.yaml index
        """
    )
    
    parser.add_argument(
        'files',
        nargs='*',
        help='Names of specific documents to process (without .mdx extension). If not specified, all documents will be processed.'
    )
    
    parser.add_argument(
        '--config',
        '-c',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    
    parser.add_argument(
        '--step',
        '-s',
        choices=['all', 'download', 'convert', 'translate'],
        default='all',
        help='Process step to run: all (default), download (resources only), convert (MDX to MD), translate (EN to ZH)'
    )
    
    parser.add_argument(
        '--version',
        '-v',
        action='version',
        version='HF-Doc 0.1.0'
    )
    
    return parser.parse_args()


async def async_main():
    """Async main function."""
    args = parse_args()
    
    # Check if config file exists
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"⚠️  Config file not found: {config_path}")
        print(f"Creating default config file...")
    
    # Check if .env file exists
    env_file = Path('.env')
    if not env_file.exists():
        print(f"\n⚠️  Warning: .env file not found!")
        print(f"Please create a .env file based on .env.example")
        print(f"You can copy .env.example to .env and fill in your API keys:")
        print(f"  cp .env.example .env")
        print(f"\nContinuing with environment variables from shell...")
    
    try:
        # Load configuration
        print("\n⚙️  Loading configuration...")
        config = load_config(args.config)
        print("✓ Configuration loaded")
        
        # Print configuration summary
        print(f"\n📋 Configuration Summary:")
        print(f"  Model: {config.llm.model}")
        print(f"  Base URL: {config.llm.base_url}")
        print(f"  API Key Env: {config.llm.api_key_env}")
        print(f"  Source Dir: {config.paths.source_dir}")
        print(f"  Output Dir: {config.paths.output_base_dir}")
        
        # Validate API key only when an LLM is required
        requires_llm = args.step in ('all', 'convert', 'translate')
        if requires_llm:
            try:
                api_key = config.llm.api_key
                print(f"  API Key: {'*' * 8}{api_key[-4:] if len(api_key) > 4 else '****'}")
            except ValueError as e:
                print(f"\n❌ Error: {e}")
                print(f"Please set the {config.llm.api_key_env} environment variable in your .env file")
                return 1
        else:
            print("  API Key: not required for download step")
        
        # Determine which files to process
        filenames = args.files if args.files else None
        
        if filenames:
            print(f"\n📝 Processing {len(filenames)} specific document(s): {', '.join(filenames)}")
        else:
            # Count input files based on step
            if args.step == 'translate':
                files = list(config.paths.en_dir.glob("*.md"))
                print(f"\n📝 Processing all {len(files)} documents in {config.paths.en_dir}")
            else:
                files = list(config.paths.source_dir.glob("*.mdx"))
                print(f"\n📝 Processing all {len(files)} documents in {config.paths.source_dir}")
        
        # Show step info
        step_names = {
            'all': 'All steps (download → convert → translate)',
            'download': 'Download resources only',
            'convert': 'Convert MDX to MD only',
            'translate': 'Translate to Chinese only'
        }
        print(f"🔧 Step: {step_names.get(args.step, args.step)}")
        
        # Run pipeline
        results = await run_pipeline(config, filenames, step=args.step)
        
        # Determine exit code
        failed_count = sum(1 for r in results if r.get("error"))
        
        if failed_count == 0:
            print(f"\n✅ All documents processed successfully!")
            return 0
        else:
            print(f"\n⚠️  Completed with {failed_count} error(s)")
            return 1
            
    except KeyboardInterrupt:
        print(f"\n\n⚠️  Interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return 1


def main():
    """Main entry point."""
    try:
        exit_code = asyncio.run(async_main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n\n⚠️  Interrupted by user")
        sys.exit(130)


if __name__ == "__main__":
    main()
