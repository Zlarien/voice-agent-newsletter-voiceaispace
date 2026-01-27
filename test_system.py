#!/usr/bin/env python3
"""
Quick System Test - Voice AI Newsletter
Tests all components without external API calls.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))


def test_imports():
    """Test all module imports."""
    print("1. Testing imports...")
    
    modules = [
        ("curator", "VoiceAICurator"),
        ("content_cache", "ContentCache"),
        ("newsletter_parser", "load_newsletter_highlights"),
        ("alerts", "AlertDetector"),
        ("generator", "NewsletterGenerator"),
    ]
    
    results = []
    for module_name, class_name in modules:
        try:
            module = __import__(module_name)
            if hasattr(module, class_name):
                results.append((module_name, True, "OK"))
                print(f"   [OK] {module_name}.{class_name}")
            else:
                results.append((module_name, False, f"Missing {class_name}"))
                print(f"   [FAIL] {module_name}: Missing {class_name}")
        except Exception as e:
            results.append((module_name, False, str(e)))
            print(f"   [FAIL] {module_name}: {e}")
    
    return all(r[1] for r in results)


def test_curator():
    """Test curation logic."""
    print("\n2. Testing curator...")
    
    from curator import VoiceAICurator, ContentItem
    
    curator = VoiceAICurator(min_relevance_score=1.0)
    
    test_items = [
        ContentItem(
            title="Deepgram announces Nova-3 with 30ms latency",
            url="https://example.com/1",
            source="Test",
            published_date=datetime.now(),
            summary="Voice AI startup improves STT"
        ),
        ContentItem(
            title="Random tech news about phones",
            url="https://example.com/2",
            source="Test",
            published_date=datetime.now(),
            summary="New smartphone released"
        ),
        ContentItem(
            title="ElevenLabs TTS reaches 100M users",
            url="https://example.com/3",
            source="Test",
            published_date=datetime.now(),
            summary="Text-to-speech platform growth"
        ),
    ]
    
    curated = curator.curate(test_items)
    
    print(f"   Input: {len(test_items)} items")
    print(f"   Output: {len(curated)} relevant items")
    
    for item in curated:
        print(f"   - [{item.relevance_score:.1f}] {item.title[:50]}")
    
    # Should have filtered out the phone news
    return len(curated) >= 2


def test_alerts():
    """Test alert detection."""
    print("\n3. Testing alerts...")
    
    from alerts import AlertDetector, AlertPriority
    from dataclasses import dataclass
    
    @dataclass
    class TestItem:
        title: str
        summary: str
        url: str = "https://example.com"
    
    detector = AlertDetector()
    
    test_items = [
        TestItem(
            title="Cartesia raises $50M Series B",
            summary="Voice AI TTS startup secures funding"
        ),
        TestItem(
            title="New paper on speech recognition",
            summary="Academic research published"
        ),
    ]
    
    alerts = detector.detect_alerts(test_items)
    
    print(f"   Found {len(alerts)} alerts")
    for alert in alerts:
        print(f"   - [{alert.priority.value}] {alert.title}")
    
    return len(alerts) >= 1


def test_cache():
    """Test content cache."""
    print("\n4. Testing content cache...")
    
    from content_cache import ContentCache
    import tempfile
    import os
    
    # Use temp directory for test
    test_dir = tempfile.mkdtemp()
    test_db = os.path.join(test_dir, "test_cache.db")
    
    try:
        cache = ContentCache(db_path=test_db)
        
        # Add item (returns tuple: (is_new, item_id))
        result = cache.add_item(
            url="https://test.com/article",
            title="Test Article",
            source="Test",
            summary="Test summary"
        )
        added = result[0] if isinstance(result, tuple) else result
        
        print(f"   Add item: {'OK' if added else 'FAIL'}")
        
        # Check duplicate
        result_again = cache.add_item(
            url="https://test.com/article",
            title="Test Article",
            source="Test",
            summary="Test summary"
        )
        added_again = result_again[0] if isinstance(result_again, tuple) else result_again
        
        print(f"   Duplicate check: {'OK (blocked)' if not added_again else 'FAIL'}")
        
        # Get items
        items = cache.get_items(days=1)
        print(f"   Retrieved: {len(items)} items")
        
        # Close connection before cleanup
        del cache
        
        return added and not added_again
        
    finally:
        # Clean up
        try:
            import shutil
            shutil.rmtree(test_dir, ignore_errors=True)
        except Exception:
            pass  # Ignore cleanup errors on Windows


def test_newsletter_parser():
    """Test newsletter parsing."""
    print("\n5. Testing newsletter parser...")
    
    from newsletter_parser import load_newsletter_highlights
    
    try:
        highlights = load_newsletter_highlights()
        
        print(f"   Episode: {highlights.episode}")
        print(f"   Stories: {len(highlights.main_stories)}")
        print(f"   Funding: {len(highlights.funding_news)}")
        
        return len(highlights.main_stories) > 0
    except FileNotFoundError:
        print("   [WARN] No newsletter file found (data/latest_issue.md)")
        return True  # Not a failure, just no content yet


def main():
    """Run all tests."""
    print("=" * 60)
    print("VOICE AI NEWSLETTER - SYSTEM TEST")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Curator", test_curator),
        ("Alerts", test_alerts),
        ("Cache", test_cache),
        ("Parser", test_newsletter_parser),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"   [ERROR] {e}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {status} {name}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("All tests passed!")
        return 0
    else:
        print("Some tests failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
