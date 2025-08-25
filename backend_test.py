import requests
import sys
import json
from datetime import datetime

class TradingCardAPITester:
    def __init__(self, base_url="https://cardvault-1.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params)
            elif method == 'POST':
                response = self.session.post(url, json=data, params=params)
            elif method == 'DELETE':
                response = self.session.delete(url)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict):
                        if 'cards' in response_data:
                            print(f"   Found {len(response_data['cards'])} cards")
                        elif 'sets' in response_data:
                            print(f"   Found {len(response_data['sets'])} sets")
                        elif 'collections' in response_data:
                            print(f"   Found {len(response_data['collections'])} collections")
                except:
                    pass
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text[:200]}")

            return success, response.json() if response.content else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health endpoint"""
        return self.run_test("Health Check", "GET", "health", 200)

    def test_card_search_pokemon(self):
        """Test Pokemon card search"""
        return self.run_test(
            "Pokemon Card Search (Charizard)",
            "GET",
            "cards/search",
            200,
            params={"query": "Charizard", "game": "pokemon", "limit": 5}
        )

    def test_card_search_yugioh(self):
        """Test Yu-Gi-Oh card search"""
        return self.run_test(
            "Yu-Gi-Oh Card Search (Blue-Eyes White Dragon)",
            "GET",
            "cards/search",
            200,
            params={"query": "Blue-Eyes White Dragon", "game": "yugioh", "limit": 5}
        )

    def test_card_search_mtg(self):
        """Test Magic: The Gathering card search"""
        return self.run_test(
            "MTG Card Search (Lightning Bolt)",
            "GET",
            "cards/search",
            200,
            params={"query": "Lightning Bolt", "game": "mtg", "limit": 5}
        )

    def test_card_search_all_games(self):
        """Test search across all games"""
        return self.run_test(
            "All Games Card Search (Dragon)",
            "GET",
            "cards/search",
            200,
            params={"query": "Dragon", "limit": 10}
        )

    def test_get_card_sets(self):
        """Test getting card sets"""
        return self.run_test(
            "Get Card Sets",
            "GET",
            "sets",
            200,
            params={"limit": 20}
        )

    def test_get_card_sets_pokemon(self):
        """Test getting Pokemon sets"""
        return self.run_test(
            "Get Pokemon Sets",
            "GET",
            "sets",
            200,
            params={"game": "pokemon", "limit": 10}
        )

    def test_get_collections(self):
        """Test getting collections"""
        return self.run_test(
            "Get Collections",
            "GET",
            "collections",
            200
        )

    def test_create_collection(self):
        """Test creating a collection"""
        test_collection = {
            "name": f"Test Collection {datetime.now().strftime('%H%M%S')}",
            "description": "A test collection for API testing"
        }
        
        success, response = self.run_test(
            "Create Collection",
            "POST",
            "collection",
            200,
            data=test_collection
        )
        
        return success, response.get('id') if success else None

    def test_invalid_search(self):
        """Test invalid search parameters"""
        return self.run_test(
            "Invalid Search (empty query)",
            "GET",
            "cards/search",
            422,  # Validation error expected
            params={"query": "", "limit": 5}
        )

    def test_search_no_results(self):
        """Test search with no results"""
        return self.run_test(
            "Search No Results (gibberish)",
            "GET",
            "cards/search",
            200,
            params={"query": "xyzabcnonexistentcard123", "limit": 5}
        )

def main():
    print("🚀 Starting Trading Card Collection Manager API Tests")
    print("=" * 60)
    
    tester = TradingCardAPITester()
    
    # Basic health check
    print("\n📋 BASIC HEALTH CHECKS")
    tester.test_health_check()
    
    # Card search tests
    print("\n🔍 CARD SEARCH TESTS")
    tester.test_card_search_pokemon()
    tester.test_card_search_yugioh()
    tester.test_card_search_mtg()
    tester.test_card_search_all_games()
    
    # Sets tests
    print("\n📚 CARD SETS TESTS")
    tester.test_get_card_sets()
    tester.test_get_card_sets_pokemon()
    
    # Collections tests
    print("\n📁 COLLECTIONS TESTS")
    tester.test_get_collections()
    success, collection_id = tester.test_create_collection()
    
    # Edge cases
    print("\n⚠️  EDGE CASE TESTS")
    tester.test_invalid_search()
    tester.test_search_no_results()
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed! Backend API is working correctly.")
        return 0
    else:
        failed_tests = tester.tests_run - tester.tests_passed
        print(f"❌ {failed_tests} test(s) failed. Please check the backend implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())