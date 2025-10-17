#!/usr/bin/env python3
"""
IndiaMART Marketplace API Backend Test Suite
Tests all backend API endpoints for functionality and error handling.
"""

import requests
import json
import sys
from typing import Dict, Any, Optional

# Backend URL from the review request
BASE_URL = "https://indiamart-clone-4.preview.emergentagent.com/api"

class APITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.auth_token = None
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, status_code: int = None, 
                 response_data: Any = None, error: str = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "status_code": status_code,
            "error": error
        }
        if response_data and isinstance(response_data, dict):
            result["response_keys"] = list(response_data.keys())
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if status_code:
            print(f"    Status: {status_code}")
        if error:
            print(f"    Error: {error}")
        if response_data and success:
            if isinstance(response_data, dict):
                print(f"    Response keys: {list(response_data.keys())}")
            elif isinstance(response_data, list) and len(response_data) > 0:
                print(f"    Response: List with {len(response_data)} items")
        print()

    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    params: Dict = None, use_auth: bool = False) -> tuple:
        """Make HTTP request and return (success, status_code, response_data, error)"""
        url = f"{self.base_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if use_auth and self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url, headers=headers, params=params, timeout=30)
            elif method.upper() == "POST":
                response = self.session.post(url, headers=headers, json=data, params=params, timeout=30)
            elif method.upper() == "PUT":
                response = self.session.put(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, headers=headers, timeout=30)
            else:
                return False, None, None, f"Unsupported method: {method}"
            
            # Try to parse JSON response
            try:
                response_data = response.json()
            except:
                response_data = response.text
            
            success = 200 <= response.status_code < 300
            error = None if success else f"HTTP {response.status_code}: {response_data}"
            
            return success, response.status_code, response_data, error
            
        except requests.exceptions.Timeout:
            return False, None, None, "Request timeout"
        except requests.exceptions.ConnectionError:
            return False, None, None, "Connection error"
        except Exception as e:
            return False, None, None, f"Request failed: {str(e)}"

    def test_auth_signup(self):
        """Test user signup"""
        test_data = {
            "name": "Test Buyer User",
            "email": "testbuyer@indiamart.com",
            "password": "testpassword123",
            "role": "buyer"
        }
        
        success, status_code, response_data, error = self.make_request(
            "POST", "/auth/signup", data=test_data
        )
        
        self.log_test("Auth - Signup New Buyer", success, status_code, response_data, error)
        
        if success and response_data and "access_token" in response_data:
            self.auth_token = response_data["access_token"]
            return True
        return False

    def test_auth_login_existing(self):
        """Test login with existing credentials"""
        # Test buyer login
        buyer_data = {
            "email": "buyer@test.com",
            "password": "password123"
        }
        
        success, status_code, response_data, error = self.make_request(
            "POST", "/auth/login", data=buyer_data
        )
        
        self.log_test("Auth - Login Existing Buyer", success, status_code, response_data, error)
        
        if success and response_data and "access_token" in response_data:
            self.auth_token = response_data["access_token"]
            
        # Test seller login
        seller_data = {
            "email": "seller@test.com", 
            "password": "password123"
        }
        
        success2, status_code2, response_data2, error2 = self.make_request(
            "POST", "/auth/login", data=seller_data
        )
        
        self.log_test("Auth - Login Existing Seller", success2, status_code2, response_data2, error2)
        
        return success or success2

    def test_auth_me(self):
        """Test get current user info"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/auth/me", use_auth=True
        )
        
        self.log_test("Auth - Get Current User Info", success, status_code, response_data, error)
        return success

    def test_categories(self):
        """Test category endpoints"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/categories"
        )
        
        self.log_test("Categories - List All Categories", success, status_code, response_data, error)
        return success

    def test_products_list(self):
        """Test product listing"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/products"
        )
        
        self.log_test("Products - List All Products", success, status_code, response_data, error)
        return success

    def test_products_search(self):
        """Test product search"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/products", params={"search": "headphones"}
        )
        
        self.log_test("Products - Search for 'headphones'", success, status_code, response_data, error)
        return success

    def test_products_filter_by_category(self):
        """Test product filtering by category"""
        # First get categories to get a valid category_id
        cat_success, _, cat_data, _ = self.make_request("GET", "/categories")
        
        if cat_success and cat_data and len(cat_data) > 0:
            category_id = cat_data[0].get("id")
            if category_id:
                success, status_code, response_data, error = self.make_request(
                    "GET", "/products", params={"category": category_id}
                )
                self.log_test("Products - Filter by Category", success, status_code, response_data, error)
                return success
        
        self.log_test("Products - Filter by Category", False, None, None, "No categories available for testing")
        return False

    def test_product_details(self):
        """Test getting single product details"""
        # First get products to get a valid product_id
        prod_success, _, prod_data, _ = self.make_request("GET", "/products")
        
        if prod_success and prod_data and len(prod_data) > 0:
            product_id = prod_data[0].get("id")
            if product_id:
                success, status_code, response_data, error = self.make_request(
                    "GET", f"/products/{product_id}"
                )
                self.log_test("Products - Get Single Product Details", success, status_code, response_data, error)
                return success
        
        self.log_test("Products - Get Single Product Details", False, None, None, "No products available for testing")
        return False

    def test_wishlist_get(self):
        """Test get user's wishlist"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/wishlist", use_auth=True
        )
        
        self.log_test("Wishlist - Get User Wishlist", success, status_code, response_data, error)
        return success

    def test_wishlist_add(self):
        """Test add product to wishlist"""
        # First get products to get a valid product_id
        prod_success, _, prod_data, _ = self.make_request("GET", "/products")
        
        if prod_success and prod_data and len(prod_data) > 0:
            product_id = prod_data[0].get("id")
            if product_id:
                success, status_code, response_data, error = self.make_request(
                    "POST", f"/wishlist/{product_id}", use_auth=True
                )
                self.log_test("Wishlist - Add Product to Wishlist", success, status_code, response_data, error)
                return success
        
        self.log_test("Wishlist - Add Product to Wishlist", False, None, None, "No products available for testing")
        return False

    def test_cart_get(self):
        """Test get user's cart"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/cart", use_auth=True
        )
        
        self.log_test("Cart - Get User Cart", success, status_code, response_data, error)
        return success

    def test_cart_add(self):
        """Test add item to cart"""
        # First get products to get a valid product_id
        prod_success, _, prod_data, _ = self.make_request("GET", "/products")
        
        if prod_success and prod_data and len(prod_data) > 0:
            product_id = prod_data[0].get("id")
            if product_id:
                cart_data = {
                    "product_id": product_id,
                    "quantity": 2
                }
                success, status_code, response_data, error = self.make_request(
                    "POST", "/cart/add", data=cart_data, use_auth=True
                )
                self.log_test("Cart - Add Item to Cart", success, status_code, response_data, error)
                return success
        
        self.log_test("Cart - Add Item to Cart", False, None, None, "No products available for testing")
        return False

    def test_cart_update(self):
        """Test update cart item quantity"""
        # First get products to get a valid product_id
        prod_success, _, prod_data, _ = self.make_request("GET", "/products")
        
        if prod_success and prod_data and len(prod_data) > 0:
            product_id = prod_data[0].get("id")
            if product_id:
                params = {
                    "product_id": product_id,
                    "quantity": 3
                }
                success, status_code, response_data, error = self.make_request(
                    "POST", "/cart/update", params=params, use_auth=True
                )
                self.log_test("Cart - Update Item Quantity", success, status_code, response_data, error)
                return success
        
        self.log_test("Cart - Update Item Quantity", False, None, None, "No products available for testing")
        return False

    def test_orders_list(self):
        """Test list user's orders"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/orders", use_auth=True
        )
        
        self.log_test("Orders - List User Orders", success, status_code, response_data, error)
        return success

    def test_banners(self):
        """Test banner API endpoint - GET /api/banners"""
        success, status_code, response_data, error = self.make_request(
            "GET", "/banners"
        )
        
        # Basic API test
        self.log_test("Banners - Get All Active Banners", success, status_code, response_data, error)
        
        if not success:
            return False
        
        # Detailed validation for banner requirements
        if not isinstance(response_data, list):
            print(f"    ❌ Expected list response, got {type(response_data)}")
            return False
        
        # Check banner count (should be 3 as per seeded data)
        if len(response_data) != 3:
            print(f"    ❌ Expected 3 banners, got {len(response_data)}")
            return False
        
        print(f"    ✅ Banner count correct: {len(response_data)} banners")
        
        # Validate each banner structure
        required_fields = ['id', 'title', 'subtitle', 'image', 'link_type', 'is_active', 'order']
        
        for i, banner in enumerate(response_data):
            # Check required fields exist
            for field in required_fields:
                if field not in banner:
                    print(f"    ❌ Banner {i+1} missing required field: {field}")
                    return False
            
            # Validate field types and values
            if not isinstance(banner['id'], str) or not banner['id']:
                print(f"    ❌ Banner {i+1} invalid id field")
                return False
            
            if not isinstance(banner['title'], str) or not banner['title']:
                print(f"    ❌ Banner {i+1} invalid title field")
                return False
            
            if not isinstance(banner['subtitle'], str):
                print(f"    ❌ Banner {i+1} invalid subtitle field")
                return False
            
            if not isinstance(banner['image'], str) or not banner['image']:
                print(f"    ❌ Banner {i+1} invalid image field")
                return False
            
            if not isinstance(banner['link_type'], str) or not banner['link_type']:
                print(f"    ❌ Banner {i+1} invalid link_type field")
                return False
            
            if not isinstance(banner['is_active'], bool):
                print(f"    ❌ Banner {i+1} invalid is_active field")
                return False
            
            if not isinstance(banner['order'], int):
                print(f"    ❌ Banner {i+1} invalid order field")
                return False
            
            # Check that all banners are active
            if not banner['is_active']:
                print(f"    ❌ Banner {i+1} is not active")
                return False
        
        # Validate sorting by order field
        orders = [banner['order'] for banner in response_data]
        if orders != sorted(orders):
            print(f"    ❌ Banners not sorted by order field. Got: {orders}")
            return False
        
        print(f"    ✅ Banners correctly sorted by order: {orders}")
        
        # Validate image URLs are properly formatted
        for i, banner in enumerate(response_data):
            image_url = banner['image']
            if not (image_url.startswith('http://') or image_url.startswith('https://')):
                print(f"    ❌ Banner {i+1} image URL not properly formatted: {image_url}")
                return False
        
        print("    ✅ All image URLs are properly formatted")
        
        # Check link_type values are valid
        valid_link_types = ['category', 'product', 'none', 'external']
        for i, banner in enumerate(response_data):
            if banner['link_type'] not in valid_link_types:
                print(f"    ❌ Banner {i+1} has invalid link_type: {banner['link_type']}")
                return False
        
        print("    ✅ All link_type values are valid")
        
        # Validate that banners with link_type="category" have link_id
        for i, banner in enumerate(response_data):
            if banner['link_type'] == 'category':
                if 'link_id' not in banner or not banner['link_id']:
                    print(f"    ❌ Banner {i+1} with link_type='category' missing link_id")
                    return False
        
        print("    ✅ Category-linked banners have valid link_id")
        print("    🎉 All banner validations passed!")
        
        return True

    def run_all_tests(self):
        """Run all API tests"""
        print("=" * 60)
        print("IndiaMART Marketplace API Backend Test Suite")
        print("=" * 60)
        print(f"Testing against: {self.base_url}")
        print()
        
        # Authentication Tests
        print("🔐 AUTHENTICATION TESTS")
        print("-" * 30)
        auth_working = False
        
        # Try signup first
        if self.test_auth_signup():
            auth_working = True
        else:
            # If signup fails, try existing login
            if self.test_auth_login_existing():
                auth_working = True
        
        if auth_working:
            self.test_auth_me()
        else:
            print("⚠️  Authentication failed - skipping authenticated tests")
        
        print()
        
        # Banner Tests
        print("🎯 BANNER TESTS")
        print("-" * 30)
        self.test_banners()
        print()
        
        # Category Tests
        print("📂 CATEGORY TESTS")
        print("-" * 30)
        self.test_categories()
        print()
        
        # Product Tests
        print("🛍️  PRODUCT TESTS")
        print("-" * 30)
        self.test_products_list()
        self.test_products_search()
        self.test_products_filter_by_category()
        self.test_product_details()
        print()
        
        # Authenticated Tests (only if auth is working)
        if auth_working:
            print("🔒 AUTHENTICATED TESTS")
            print("-" * 30)
            
            # Wishlist Tests
            self.test_wishlist_get()
            self.test_wishlist_add()
            
            # Cart Tests
            self.test_cart_get()
            self.test_cart_add()
            self.test_cart_update()
            
            # Order Tests
            self.test_orders_list()
        else:
            print("🔒 AUTHENTICATED TESTS - SKIPPED (No valid auth token)")
        
        print()
        
        # Summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        print()
        
        # Failed tests details
        failed_tests = [result for result in self.test_results if not result["success"]]
        if failed_tests:
            print("FAILED TESTS:")
            for test in failed_tests:
                print(f"❌ {test['test']}")
                if test['error']:
                    print(f"   Error: {test['error']}")
        else:
            print("🎉 All tests passed!")
        
        return self.test_results

def main():
    """Main test runner"""
    tester = APITester()
    results = tester.run_all_tests()
    
    # Exit with error code if any tests failed
    failed_count = sum(1 for result in results if not result["success"])
    sys.exit(failed_count)

if __name__ == "__main__":
    main()