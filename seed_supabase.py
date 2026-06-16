import json
import os
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def migrate_articles():
    print("Memulai migrasi artikel...")
    articles_file = "articles.json"
    if not os.path.exists(articles_file):
        print(f"File {articles_file} tidak ditemukan.")
        return
        
    with open(articles_file, "r") as f:
        articles = json.load(f)
        
    for article in articles:
        # Hapus ID agar digenerate oleh Supabase atau biarkan saja jika tabel membolehkan override
        data = {
            "title": article["title"],
            "category": article["category"],
            "content": article["content"],
            "image": article.get("image", "")
        }
        try:
            res = supabase.table("articles").insert(data).execute()
            print(f"Sukses migrasi artikel: {article['title']}")
        except Exception as e:
            print(f"Gagal migrasi artikel '{article['title']}': {e}")

def migrate_products():
    print("\nMemulai migrasi produk...")
    products_file = "products.json"
    if not os.path.exists(products_file):
        print(f"File {products_file} tidak ditemukan.")
        return
        
    with open(products_file, "r") as f:
        products = json.load(f)
        
    for product in products:
        data = {
            "name": product["name"],
            "description": product.get("description", ""),
            "price": product["price"],
            "rating": product["rating"],
            "skin_type": product["skin_type"],
            "ingredients": product.get("ingredients", []),
            "image": product.get("image", "")
        }
        try:
            res = supabase.table("products").insert(data).execute()
            print(f"Sukses migrasi produk: {product['name']}")
        except Exception as e:
            print(f"Gagal migrasi produk '{product['name']}': {e}")

if __name__ == "__main__":
    print("--- MIGRASI DATA KE SUPABASE ---")
    migrate_articles()
    migrate_products()
    print("\nSelesai!")
