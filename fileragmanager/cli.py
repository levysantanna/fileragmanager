#!/usr/bin/env python3
"""
Command-line interface for FileRAGManager
"""

import sys
import click
from pathlib import Path
from typing import Optional
import json

from .core.analyzer import FileAnalyzer
from .core.organizer import FileOrganizer
from .core.config import get_config, update_config
from .core.models import OrganizationStrategy
from loguru import logger


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file path')
def cli(verbose: bool, config: Optional[str]):
    """FileRAGManager - AI-Powered File Organization System"""
    if verbose:
        logger.add(sys.stderr, level="DEBUG")
    else:
        logger.add(sys.stderr, level="INFO")
    
    if config:
        # Load custom configuration
        pass


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option('--output', '-o', type=click.Path(), help='Output file for analysis results')
@click.option('--max-files', type=int, help='Maximum number of files to analyze')
def analyze(directory: Path, output: Optional[str], max_files: Optional[int]):
    """Analyze a directory and learn file patterns"""
    click.echo(f"🔍 Analyzing directory: {directory}")
    
    try:
        # Update configuration if max_files is specified
        if max_files:
            update_config(max_files_per_analysis=max_files)
        
        # Create analyzer
        analyzer = FileAnalyzer()
        
        # Progress callback
        def progress_callback(files_processed: int, dirs_processed: int):
            click.echo(f"  Processed {files_processed} files from {dirs_processed} directories...")
        
        # Run analysis
        with click.progressbar(length=100, label='Analyzing filesystem') as bar:
            result = analyzer.analyze_directory(directory, progress_callback)
            bar.update(100)
        
        # Display results
        click.echo("\n📊 Analysis Results:")
        click.echo(f"  Total files: {result.total_files:,}")
        click.echo(f"  Total size: {_format_size(result.total_size)}")
        click.echo(f"  Work style: {result.user_profile.work_style.value.title()}")
        click.echo(f"  Patterns found: {len(result.patterns)}")
        click.echo(f"  Recommendations: {len(result.recommendations)}")
        
        # Display file types
        click.echo("\n📁 File Types:")
        for file_type, count in result.file_types.items():
            click.echo(f"  {file_type}: {count:,} files")
        
        # Display patterns
        if result.patterns:
            click.echo("\n🔍 Patterns Detected:")
            for pattern in result.patterns:
                click.echo(f"  {pattern.pattern_type}: {pattern.frequency} files (confidence: {pattern.confidence:.2f})")
        
        # Display recommendations
        if result.recommendations:
            click.echo("\n💡 Organization Recommendations:")
            for i, rec in enumerate(result.recommendations, 1):
                click.echo(f"  {i}. {rec.strategy.value.replace('_', ' ').title()}")
                click.echo(f"     Description: {rec.description}")
                click.echo(f"     Confidence: {rec.confidence:.2f}")
                click.echo(f"     Files to move: {len(rec.file_moves):,}")
                click.echo()
        
        # Save results if output specified
        if output:
            _save_analysis_results(result, output)
            click.echo(f"💾 Analysis results saved to: {output}")
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        click.echo(f"❌ Analysis failed: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('analysis_file', type=click.Path(exists=True, path_type=Path))
@click.option('--strategy', '-s', type=click.Choice([s.value for s in OrganizationStrategy]), 
              help='Organization strategy to use')
@click.option('--preview', '-p', is_flag=True, help='Show preview without executing')
@click.option('--dry-run', is_flag=True, help='Show what would be done without making changes')
def organize(analysis_file: Path, strategy: Optional[str], preview: bool, dry_run: bool):
    """Organize files based on analysis results"""
    click.echo(f"📋 Loading analysis from: {analysis_file}")
    
    try:
        # Load analysis results
        with open(analysis_file, 'r') as f:
            analysis_data = json.load(f)
        
        # Find the best strategy
        if strategy:
            selected_strategy = OrganizationStrategy(strategy)
        else:
            # Use the highest confidence recommendation
            recommendations = analysis_data.get('recommendations', [])
            if not recommendations:
                click.echo("❌ No recommendations found in analysis file", err=True)
                sys.exit(1)
            
            best_rec = max(recommendations, key=lambda r: r['confidence'])
            selected_strategy = OrganizationStrategy(best_rec['strategy'])
            click.echo(f"🎯 Using strategy: {selected_strategy.value.replace('_', ' ').title()}")
        
        # Find the recommendation for the selected strategy
        recommendation = None
        for rec in analysis_data.get('recommendations', []):
            if rec['strategy'] == selected_strategy.value:
                recommendation = rec
                break
        
        if not recommendation:
            click.echo(f"❌ No recommendation found for strategy: {selected_strategy.value}", err=True)
            sys.exit(1)
        
        # Display preview
        click.echo(f"\n📋 Organization Preview:")
        click.echo(f"  Strategy: {recommendation['description']}")
        click.echo(f"  Confidence: {recommendation['confidence']:.2f}")
        click.echo(f"  Files to move: {len(recommendation['file_moves']):,}")
        
        # Show estimated impact
        impact = recommendation['estimated_impact']
        click.echo(f"  Estimated time: {impact.get('estimated_time', 0):.1f} seconds")
        
        # Show sample moves
        click.echo(f"\n📁 Sample file moves:")
        for i, move in enumerate(recommendation['file_moves'][:5]):
            click.echo(f"  {Path(move['from']).name} → {move['to']}")
        
        if len(recommendation['file_moves']) > 5:
            click.echo(f"  ... and {len(recommendation['file_moves']) - 5} more files")
        
        if preview or dry_run:
            click.echo("\n✅ Preview complete. Use --execute to apply changes.")
            return
        
        # Confirm execution
        if not click.confirm("\n⚠️  Do you want to proceed with file organization?"):
            click.echo("❌ Operation cancelled.")
            return
        
        # Execute organization
        click.echo("\n🚀 Executing file organization...")
        organizer = FileOrganizer()
        
        # Convert moves to operations
        operations = []
        for move in recommendation['file_moves']:
            operations.append({
                'operation_type': 'move',
                'source_path': Path(move['from']),
                'target_path': Path(move['to'])
            })
        
        # Execute operations
        with click.progressbar(operations, label='Moving files') as bar:
            results = organizer.execute_operations(operations)
            for result in results:
                bar.update(1)
        
        # Show results
        successful = sum(1 for r in results if r['success'])
        failed = len(results) - successful
        
        click.echo(f"\n✅ Organization complete!")
        click.echo(f"  Successful moves: {successful:,}")
        click.echo(f"  Failed moves: {failed:,}")
        
        if failed > 0:
            click.echo("\n❌ Failed operations:")
            for result in results:
                if not result['success']:
                    click.echo(f"  {result['operation']['source_path']}: {result['error_message']}")
        
    except Exception as e:
        logger.error(f"Organization failed: {e}")
        click.echo(f"❌ Organization failed: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, path_type=Path))
def stats(directory: Path):
    """Show filesystem statistics"""
    click.echo(f"📊 Analyzing statistics for: {directory}")
    
    try:
        from .fs_engine.scanner import FileScanner
        
        scanner = FileScanner()
        stats = scanner.get_directory_stats(directory)
        
        if not stats:
            click.echo("❌ Could not retrieve statistics", err=True)
            sys.exit(1)
        
        click.echo(f"\n📈 Directory Statistics:")
        click.echo(f"  Total files: {stats['total_files']:,}")
        click.echo(f"  Total directories: {stats['total_dirs']:,}")
        click.echo(f"  Total size: {_format_size(stats['total_size'])}")
        click.echo(f"  Recent files (last 7 days): {len(stats['recent_files']):,}")
        
        # Show file types
        if stats['file_types']:
            click.echo(f"\n📁 File Types (top 10):")
            sorted_types = sorted(stats['file_types'].items(), key=lambda x: x[1], reverse=True)
            for ext, count in sorted_types[:10]:
                click.echo(f"  {ext}: {count:,} files")
        
        # Show largest files
        if stats['largest_files']:
            click.echo(f"\n📦 Largest Files:")
            for file_path, size in stats['largest_files'][:5]:
                click.echo(f"  {Path(file_path).name}: {_format_size(size)}")
        
    except Exception as e:
        logger.error(f"Statistics failed: {e}")
        click.echo(f"❌ Statistics failed: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--key', '-k', help='Configuration key to set')
@click.option('--value', '-v', help='Configuration value to set')
@click.option('--list', '-l', is_flag=True, help='List current configuration')
def config(key: Optional[str], value: Optional[str], list: bool):
    """Manage configuration settings"""
    config = get_config()
    
    if list:
        click.echo("⚙️  Current Configuration:")
        for attr_name in dir(config):
            if not attr_name.startswith('_') and not callable(getattr(config, attr_name)):
                attr_value = getattr(config, attr_name)
                if isinstance(attr_value, (list, set)):
                    attr_value = list(attr_value)
                click.echo(f"  {attr_name}: {attr_value}")
        return
    
    if key and value:
        try:
            # Convert value to appropriate type
            if value.lower() in ('true', 'false'):
                value = value.lower() == 'true'
            elif value.isdigit():
                value = int(value)
            
            update_config(**{key: value})
            click.echo(f"✅ Configuration updated: {key} = {value}")
        except Exception as e:
            click.echo(f"❌ Failed to update configuration: {e}", err=True)
            sys.exit(1)
    else:
        click.echo("Usage: config --key KEY --value VALUE or config --list")


@cli.command()
def version():
    """Show version information"""
    from . import __version__
    click.echo(f"FileRAGManager version {__version__}")


def _format_size(size_bytes: int) -> str:
    """Format size in bytes to human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def _save_analysis_results(result, output_path: str):
    """Save analysis results to file"""
    # Convert result to JSON-serializable format
    result_dict = {
        'total_files': result.total_files,
        'total_size': result.total_size,
        'file_types': {k.value: v for k, v in result.file_types.items()},
        'user_profile': {
            'work_style': result.user_profile.work_style.value,
            'preferred_strategies': [s.value for s in result.user_profile.preferred_strategies]
        },
        'patterns': [
            {
                'pattern_type': p.pattern_type,
                'frequency': p.frequency,
                'confidence': p.confidence,
                'examples': p.examples
            }
            for p in result.patterns
        ],
        'recommendations': [
            {
                'strategy': r.strategy.value,
                'description': r.description,
                'confidence': r.confidence,
                'file_moves': r.file_moves,
                'estimated_impact': r.estimated_impact
            }
            for r in result.recommendations
        ]
    }
    
    with open(output_path, 'w') as f:
        json.dump(result_dict, f, indent=2)


def main():
    """Main entry point"""
    cli()


if __name__ == '__main__':
    main()
