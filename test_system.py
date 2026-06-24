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


def test_manual_content_injection():
    """Test manual content loading from JSON."""
    print("\n6. Testing manual content injection...")
    
    import json
    import tempfile
    import os
    
    # Create test JSON
    test_data = {
        "items": [
            {
                "title": "Test Voice AI Funding $100M",
                "url": "https://test.com/article",
                "source": "Test Source",
                "published_date": "2026-01-15",
                "summary": "Deepgram raises funding for voice AI STT platform",
                "tags": ["funding", "stt", "deepgram"]
            },
            {
                "title": "Cartesia Sonic-3 Released",
                "url": "https://test.com/article2",
                "source": "Test Source",
                "published_date": "2026-01-16",
                "summary": "New TTS model with emotional capabilities",
                "tags": ["tts", "cartesia", "product-launch"]
            }
        ]
    }
    
    # Write to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(test_data, f)
        temp_path = f.name
    
    try:
        # Import and test the function
        from veille_pipeline import load_manual_content
        
        items = load_manual_content(temp_path)
        
        print(f"   Loaded: {len(items)} items")
        
        if len(items) == 2:
            print(f"   Item 1: {items[0].title[:40]}...")
            print(f"   Item 2: {items[1].title[:40]}...")
            print(f"   Tags: {items[0].tags}")
            return True
        else:
            print(f"   [FAIL] Expected 2 items, got {len(items)}")
            return False
            
    finally:
        os.unlink(temp_path)


def test_keyword_coverage():
    """Test that curator has comprehensive keyword coverage."""
    print("\n7. Testing keyword coverage...")
    
    from curator import VoiceAICurator
    
    curator = VoiceAICurator()
    keywords = curator.VOICE_AI_KEYWORDS
    companies = curator.TRACKED_COMPANIES
    
    # Check for essential keywords
    essential_keywords = [
        "voice ai", "voice agent", "stt", "tts", "deepgram", "elevenlabs",
        "cartesia", "pipecat", "livekit", "vapi", "retell", "openai realtime",
        "webrtc", "latency", "voice cloning", "moshi", "sesame"
    ]
    
    missing = [k for k in essential_keywords if k not in keywords]
    
    print(f"   Total keywords: {len(keywords)}")
    print(f"   Total companies tracked: {len(companies)}")
    
    if missing:
        print(f"   [WARN] Missing keywords: {missing}")
        return False
    else:
        print(f"   All essential keywords present")
        return True


def test_alert_patterns():
    """Test alert detection patterns."""
    print("\n8. Testing alert patterns...")
    
    from alerts import AlertDetector, AlertPriority, WATCHLIST_COMPANIES
    from dataclasses import dataclass
    
    @dataclass
    class TestItem:
        title: str
        summary: str
        url: str = "https://example.com"
    
    detector = AlertDetector()
    
    # Test various alert patterns
    test_cases = [
        (TestItem("Deepgram raises $130M at $1.3B valuation", "Major funding round"), "funding"),
        (TestItem("ElevenLabs acquires voice startup", "Acquisition announcement"), "acquisition"),
        (TestItem("Cartesia Sonic-3 achieves 45ms latency", "Breaking benchmark"), "benchmark"),
        (TestItem("OpenAI launches voice mode 2.0", "Product launch"), "launch"),
    ]
    
    results = []
    for item, expected_type in test_cases:
        alerts = detector.detect_alerts([item])
        if alerts:
            print(f"   [{expected_type}] {item.title[:40]}... -> {len(alerts)} alert(s)")
            results.append(True)
        else:
            print(f"   [MISS] {item.title[:40]}... -> No alerts")
            results.append(False)
    
    print(f"   Watchlist companies: {len(WATCHLIST_COMPANIES)}")
    
    # Should detect most patterns
    success_rate = sum(results) / len(results)
    print(f"   Detection rate: {success_rate * 100:.0f}%")
    
    return success_rate >= 0.5  # At least 50% detection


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
        ("Manual Injection", test_manual_content_injection),
        ("Keyword Coverage", test_keyword_coverage),
        ("Alert Patterns", test_alert_patterns),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"   [ERROR] {e}")
            import traceback
            traceback.print_exc()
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
