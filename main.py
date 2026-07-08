from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import uvicorn
import numpy as np
import io
import os
import requests
import base64
import json
import uuid
import cloudinary
import cloudinary.uploader
from supabase import create_client, Client

# --- KONFIGURASI CLOUDINARY ---
if not os.environ.get("CLOUDINARY_URL"):
    cloudinary.config(
        cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME", "da8jb65fg"),
        api_key=os.environ.get("CLOUDINARY_API_KEY", "467384967494836"),
        api_secret=os.environ.get("CLOUDINARY_API_SECRET", "DZ3l8gx6Gkz7LnvYpZlQMOqDPK8"),
        secure=True
    )

# --- KONFIGURASI SUPABASE ---
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")
supabase_client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = FastAPI(title="Skin Pick API", description="Backend dengan Product & Article Management & WP")

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- KONFIGURASI PATH ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.json")
ARTICLES_FILE = os.path.join(BASE_DIR, "articles.json")

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# Mount Static Files
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# --- KONFIGURASI ROBOFLOW ---
ROBOFLOW_API_KEY = "x4ZsPKL12idUmhE3rmgd"
WORKFLOW_ID = "general-segmentation-api"
WORKSPACE_NAME = "zakis-workspace-f0ykk"
ROBOFLOW_WORKFLOW_URL = f"https://serverless.roboflow.com/infer/workflows/{WORKSPACE_NAME}/{WORKFLOW_ID}"

INGREDIENTS_FILE = os.path.join(BASE_DIR, "ingredients.json")

# --- LOGIKA DATABASE JSON ---
# --- LOGIKA DATABASE SUPABASE ---
def load_products():
    try:
        response = supabase_client.table("products").select("*").execute()
        return response.data if response.data else []
    except Exception as e:
        print(f"Error loading products from Supabase: {e}")
        return []

def save_product_to_supabase(product):
    try:
        response = supabase_client.table("products").insert(product).execute()
        return response.data[0] if response.data else product
    except Exception as e:
        raise Exception(f"Gagal menyimpan produk ke Supabase: {e}")

def load_ingredients_master():
    if not os.path.exists(INGREDIENTS_FILE):
        return {"ingredients": []}
    with open(INGREDIENTS_FILE, "r") as f:
        return json.load(f)

def load_articles():
    try:
        response = supabase_client.table("articles").select("*").order("id", desc=False).execute()
        return response.data if response.data else []
    except Exception as e:
        print(f"Error loading articles from Supabase: {e}")
        return []

def save_article_to_supabase(article):
    try:
        response = supabase_client.table("articles").insert(article).execute()
        return response.data[0] if response.data else article
    except Exception as e:
        raise Exception(f"Gagal menyimpan artikel ke Supabase: {e}")

# --- ENDPOINTS ---

@app.get("/", response_class=HTMLResponse)
async def upload_page(request: Request):
    """Halaman Dashboard Admin dengan Produk, Artikel, dan Kelola User"""
    
    # Ambil data user dari Supabase
    users_rows_html = ""
    try:
        response = supabase_client.table("profiles").select("*").execute()
        users = response.data
        for idx, u in enumerate(users):
            created_at = u.get("created_at", "")[:10]  # Format YYYY-MM-DD
            users_rows_html += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1);">{idx + 1}</td>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1);">{u.get('id', '')}</td>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1);">{u.get('email', '')}</td>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1);">{created_at}</td>
            </tr>
            """
    except Exception as e:
        users_rows_html = f'<tr><td colspan="4" style="text-align: center; padding: 20px; color: var(--text-dim);">Error load profiles: {e}. <br>Pastikan Trigger & tabel profiles di Supabase sudah dibuat.</td></tr>'

    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Skin Pick - Admin Panel</title>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --primary: #000000;
                --accent: #FF4D4D;
                --bg: #0F0F0F;
                --card-bg: rgba(255, 255, 255, 0.05);
                --text: #FFFFFF;
                --text-dim: #A0A0A0;
            }
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }
            body { 
                background-color: var(--bg); 
                color: var(--text);
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                overflow-x: hidden;
                padding: 40px 20px;
            }
            .container {
                width: 100%;
                max-width: 600px;
                padding: 40px;
                background: var(--card-bg);
                backdrop-filter: blur(20px);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 32px;
                box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
            }
            h1 { font-size: 32px; font-weight: 700; margin-bottom: 8px; text-align: center; }
            p.subtitle { color: var(--text-dim); text-align: center; margin-bottom: 24px; font-size: 14px; }
            
            /* Tabs Styling */
            .tabs {
                display: flex;
                gap: 8px;
                margin-bottom: 30px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                padding-bottom: 10px;
            }
            .tab-btn {
                background: transparent;
                border: none;
                color: var(--text-dim);
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                padding: 8px 16px;
                transition: all 0.3s;
                border-radius: 8px;
            }
            .tab-btn.active {
                color: var(--text);
                background: rgba(255, 255, 255, 0.1);
            }
            .tab-content {
                display: none;
            }
            .tab-content.active {
                display: block;
            }

            .form-group { margin-bottom: 20px; }
            label { display: block; font-size: 12px; font-weight: 600; text-transform: uppercase; color: var(--text-dim); margin-bottom: 8px; letter-spacing: 1px; }
            input, select, textarea {
                width: 100%;
                padding: 14px 18px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                color: white;
                font-size: 15px;
                transition: all 0.3s ease;
            }
            select {
                appearance: none;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 24 24' stroke='white'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' stroke-width='2' d='M19 9l-7 7-7-7'%3E%3C/path%3E%3C/svg%3E");
                background-repeat: no-repeat;
                background-position: right 15px center;
                background-size: 18px;
                padding-right: 40px;
            }
            input[type="checkbox"] {
                width: 18px;
                height: 18px;
                margin-right: 10px;
                cursor: pointer;
                accent-color: white;
            }
            option {
                background-color: #1A1A1A;
                color: white;
            }
            input:focus, select:focus, textarea:focus {
                outline: none;
                border-color: white;
                background: rgba(255, 255, 255, 0.08);
            }
            .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
            
            .file-upload {
                position: relative;
                border: 2px dashed rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 20px;
                text-align: center;
                transition: all 0.3s ease;
                cursor: pointer;
            }
            .file-upload:hover { border-color: white; background: rgba(255, 255, 255, 0.02); }
            .file-upload input { position: absolute; top: 0; left: 0; opacity: 0; width: 100%; height: 100%; cursor: pointer; }
            .file-upload-text { font-size: 14px; color: var(--text-dim); }
            
            button.submit-btn {
                width: 100%;
                padding: 16px;
                margin-top: 10px;
                background: white;
                color: black;
                border: none;
                border-radius: 12px;
                font-weight: 700;
                font-size: 16px;
                cursor: pointer;
                transition: all 0.3s ease;
            }
            button.submit-btn:hover { transform: scale(1.02); background: #f0f0f0; }
            button.submit-btn:active { transform: scale(0.98); }

            .success-toast {
                display: none;
                position: fixed;
                top: 20px;
                left: 50%;
                transform: translateX(-50%);
                background: #4CAF50;
                color: white;
                padding: 12px 24px;
                border-radius: 100px;
                font-weight: 600;
                z-index: 1000;
            }

            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
                font-size: 14px;
            }
            th {
                text-align: left;
                padding: 12px;
                background: rgba(255, 255, 255, 0.1);
                color: var(--text-dim);
                font-weight: 600;
                border-bottom: 1px solid rgba(255,255,255,0.2);
            }
        </style>
    </head>
    <body>
        <div id="toast" class="success-toast">Berhasil Disimpan!</div>
        <div class="container">
            <h1>Admin Panel</h1>
            <p class="subtitle">Kelola produk skincare, artikel, dan pantau pengguna aktif.</p>

            <div class="tabs">
                <button class="tab-btn active" onclick="openTab(event, 'product-tab')">Tambah Produk</button>
                <button class="tab-btn" onclick="openTab(event, 'article-tab')">Tambah Artikel</button>
                <button class="tab-btn" onclick="openTab(event, 'users-tab')">Kelola Users</button>
            </div>

            <!-- Tab 1: Tambah Produk -->
            <div id="product-tab" class="tab-content active">
                <form id="productForm">
                    <div class="form-group">
                        <label>Nama Produk</label>
                        <input type="text" name="name" placeholder="Contoh: Gentle Cleanser A" required>
                    </div>
                    
                    <div class="form-group">
                        <label>Jenis Kulit</label>
                        <select name="skin_type" required>
                            <option value="normal">Normal</option>
                            <option value="dry">Kering (Dry)</option>
                            <option value="oily">Berminyak (Oily)</option>
                            <option value="sensitive">Sensitif (Sensitive)</option>
                            <option value="combination">Kombinasi (Combination)</option>
                            <option value="oily_sensitive">Berminyak & Sensitif (Oily & Sensitive)</option>
                        </select>
                    </div>
                    
                    <div class="grid-2">
                        <div class="form-group">
                            <label>Harga (Cost)</label>
                            <input type="number" name="price" placeholder="50000" required>
                        </div>
                        <div class="form-group">
                            <label>Rating (Benefit)</label>
                            <input type="number" step="0.1" max="5" name="rating" placeholder="4.5" required>
                        </div>
                    </div>
                    
                    <div class="form-group">
                        <label>Pilih Kandungan (Ingredients)</label>
                        <div id="ingredientsList" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; background: rgba(255,255,255,0.05); padding: 15px; border-radius: 12px; font-size: 13px;">
                            <!-- Checkboxes will be populated here -->
                        </div>
                    </div>
                    
                    <div class="form-group">
                        <label>Deskripsi Produk</label>
                        <textarea name="description" placeholder="Contoh: Toner hidrasi ringan yang menenangkan kulit kemerahan..." rows="3" style="font-family: inherit; resize: vertical;" required></textarea>
                    </div>
                    
                    <div class="form-group">
                        <label>Gambar Produk</label>
                        <div class="file-upload">
                            <div class="file-upload-text" id="fileName">Klik atau tarik gambar ke sini</div>
                            <input type="file" name="image" id="imageInput" accept="image/*" required>
                        </div>
                    </div>
                    
                    <button type="submit" class="submit-btn" id="submitProductBtn">Simpan Produk</button>
                </form>
            </div>

            <!-- Tab 2: Tambah Artikel -->
            <div id="article-tab" class="tab-content">
                <form id="articleForm">
                    <div class="form-group">
                        <label>Judul Artikel</label>
                        <input type="text" name="title" placeholder="Contoh: Manfaat Niacinamide Bagi Wajah" required>
                    </div>
                    
                    <div class="form-group">
                        <label>Kategori Artikel</label>
                        <select name="category" required>
                            <option value="Skincare 101">Skincare 101</option>
                            <option value="Acne">Acne</option>
                            <option value="Anti Aging">Anti Aging</option>
                            <option value="Natural">Natural</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label>Isi Konten Artikel</label>
                        <textarea name="content" placeholder="Masukkan tulisan artikel secara lengkap..." rows="6" style="font-family: inherit; resize: vertical;" required></textarea>
                    </div>

                    <div class="form-group">
                        <label>Gambar Banner Artikel</label>
                        <div class="file-upload">
                            <div class="file-upload-text" id="articleFileName">Klik atau tarik gambar ke sini</div>
                            <input type="file" name="image" id="articleImageInput" accept="image/*" required>
                        </div>
                    </div>

                    <button type="submit" class="submit-btn" id="submitArticleBtn">Simpan Artikel</button>
                </form>
            </div>

            <!-- Tab 3: Kelola Users -->
            <div id="users-tab" class="tab-content" style="max-height: 400px; overflow-y: auto;">
                <table>
                    <thead>
                        <tr>
                            <th>No</th>
                            <th>User ID</th>
                            <th>Email</th>
                            <th>Tanggal Join</th>
                        </tr>
                    </thead>
                    <tbody>
                        <!-- USERS_TABLE_ROWS -->
                    </tbody>
                </table>
            </div>

        </div>

        <script>
            function openTab(evt, tabId) {
                const tabContents = document.getElementsByClassName("tab-content");
                for (let i = 0; i < tabContents.length; i++) {
                    tabContents[i].classList.remove("active");
                }
                const tabBtns = document.getElementsByClassName("tab-btn");
                for (let i = 0; i < tabBtns.length; i++) {
                    tabBtns[i].classList.remove("active");
                }
                document.getElementById(tabId).classList.add("active");
                evt.currentTarget.classList.add("active");
            }

            // Load Ingredients from server
            async function loadIngredients() {
                const response = await fetch('/ingredients');
                const data = await response.json();
                const container = document.getElementById('ingredientsList');
                data.ingredients.forEach(ing => {
                    const div = document.createElement('div');
                    div.innerHTML = `
                        <label style="display: flex; align-items: center; text-transform: none; font-size: 13px; cursor: pointer;">
                            <input type="checkbox" name="ingredients" value="${ing.name}" style="width: auto; margin-right: 8px;">
                            ${ing.name}
                        </label>
                    `;
                    container.appendChild(div);
                });
            }
            loadIngredients();

            // Image pick listeners
            const imageInput = document.getElementById('imageInput');
            const fileNameDisplay = document.getElementById('fileName');
            imageInput.addEventListener('change', (e) => {
                if(e.target.files.length > 0) {
                    fileNameDisplay.innerText = e.target.files[0].name;
                }
            });

            const articleImageInput = document.getElementById('articleImageInput');
            const articleFileNameDisplay = document.getElementById('articleFileName');
            articleImageInput.addEventListener('change', (e) => {
                if(e.target.files.length > 0) {
                    articleFileNameDisplay.innerText = e.target.files[0].name;
                }
            });

            // Product Submit
            const productForm = document.getElementById('productForm');
            const toast = document.getElementById('toast');
            productForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                const btn = document.getElementById('submitProductBtn');
                btn.innerText = 'Menyimpan...';
                btn.disabled = true;

                const formData = new FormData(productForm);
                try {
                    const response = await fetch('/create-product', {
                        method: 'POST',
                        body: formData
                    });
                    if(response.ok) {
                        toast.innerText = "Produk Berhasil Ditambahkan!";
                        toast.style.display = 'block';
                        productForm.reset();
                        fileNameDisplay.innerText = 'Klik atau tarik gambar ke sini';
                        setTimeout(() => { toast.style.display = 'none'; }, 3000);
                    } else {
                        alert('Gagal menyimpan produk');
                    }
                } catch (err) {
                    alert('Error: ' + err);
                } finally {
                    btn.innerText = 'Simpan Produk';
                    btn.disabled = false;
                }
            });

            // Article Submit
            const articleForm = document.getElementById('articleForm');
            articleForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                const btn = document.getElementById('submitArticleBtn');
                btn.innerText = 'Menyimpan...';
                btn.disabled = true;

                const formData = new FormData(articleForm);
                try {
                    const response = await fetch('/create-article', {
                        method: 'POST',
                        body: formData
                    });
                    if(response.ok) {
                        toast.innerText = "Artikel Berhasil Ditambahkan!";
                        toast.style.display = 'block';
                        articleForm.reset();
                        articleFileNameDisplay.innerText = 'Klik atau tarik gambar ke sini';
                        setTimeout(() => { toast.style.display = 'none'; }, 3000);
                    } else {
                        alert('Gagal menyimpan artikel');
                    }
                } catch (err) {
                    alert('Error: ' + err);
                } finally {
                    btn.innerText = 'Simpan Artikel';
                    btn.disabled = false;
                }
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content.replace("<!-- USERS_TABLE_ROWS -->", users_rows_html))

@app.get("/ingredients")
async def get_ingredients():
    return load_ingredients_master()

@app.get("/products")
async def get_all_products(request: Request):
    """Mengambil semua produk tanpa filter untuk katalog di mobile"""
    products = load_products()
    base_url = str(request.base_url).rstrip("/")
    for p in products:
        if p["image"].startswith("/"):
            p["image"] = f"{base_url}{p['image']}"
    return products

@app.post("/create-product")
async def create_product(
    name: str = Form(...),
    price: int = Form(...),
    rating: float = Form(...),
    skin_type: str = Form(...),
    description: str = Form(default=""),
    ingredients: list = Form(default=[]),
    image: UploadFile = File(...)
):
    try:
        # Upload ke Cloudinary
        upload_result = cloudinary.uploader.upload(
            image.file,
            folder="skinpick_products"
        )
        image_url = upload_result.get("secure_url")
        if not image_url:
            raise Exception("Gagal mengunggah gambar ke Cloudinary")
        
        # Simpan ke Supabase
        new_product = {
            "name": name,
            "description": description,
            "price": price,
            "rating": rating,
            "skin_type": skin_type.lower(),
            "ingredients": ingredients,
            "image": image_url # Menyimpan URL Cloudinary absolut
        }
        
        inserted_product = save_product_to_supabase(new_product)
        
        return {"message": "Produk berhasil ditambahkan", "product": inserted_product}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload-progress")
async def upload_progress(image: UploadFile = File(...)):
    try:
        # Upload ke Cloudinary
        upload_result = cloudinary.uploader.upload(
            image.file,
            folder="skinpick_progress_tracker"
        )
        image_url = upload_result.get("secure_url")
        if not image_url:
            raise Exception("Gagal mengunggah gambar progres ke Cloudinary")
            
        return {"secure_url": image_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/articles")
async def get_articles():
    return load_articles()

@app.post("/create-article")
async def create_article(
    title: str = Form(...),
    category: str = Form(...),
    content: str = Form(...),
    image: UploadFile = File(...)
):
    try:
        # Upload ke Cloudinary
        upload_result = cloudinary.uploader.upload(
            image.file,
            folder="skinpick_articles"
        )
        image_url = upload_result.get("secure_url")
        if not image_url:
            raise Exception("Gagal mengunggah gambar artikel ke Cloudinary")

        # Simpan ke Supabase
        new_article = {
            "title": title,
            "category": category,
            "content": content,
            "image": image_url
        }

        inserted_article = save_article_to_supabase(new_article)

        return {"message": "Artikel berhasil ditambahkan", "article": inserted_article}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict-skin")
async def predict_skin(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image_base64 = base64.b64encode(contents).decode('utf-8')

        try:
            # Panggil Roboflow Workflow API secara langsung via HTTP
            payload = {
                "api_key": ROBOFLOW_API_KEY,
                "inputs": {
                    "image": {
                        "type": "base64",
                        "value": image_base64
                    }
                }
            }

            response = requests.post(ROBOFLOW_WORKFLOW_URL, json=payload, timeout=30)
            
            if response.status_code != 200:
                raise Exception(f"Roboflow API Error: {response.text}")
                
            result = response.json()
            
            detected_label = "normal" 
            outputs = result.get('outputs', [result])
            
            if outputs:
                output_data = outputs[0]
                for key, value in output_data.items():
                    if isinstance(value, dict) and 'predictions' in value:
                        preds = value['predictions']
                        if preds:
                            top_pred = max(preds, key=lambda x: x.get('confidence', 0))
                            raw_label = top_pred.get('class', 'normal')
                            detected_label = raw_label.lower().replace("-skin", "").replace("-&-", "_").replace(" ", "_")
                            break
                    elif key == 'predictions' and isinstance(value, list):
                        if value:
                            top_pred = max(value, key=lambda x: x.get('confidence', 0))
                            raw_label = top_pred.get('class', 'normal')
                            detected_label = raw_label.lower().replace("-skin", "").replace("-&-", "_").replace(" ", "_")
                            break

            return {"skin_type": detected_label, "confidence": 1.0, "source": "Roboflow Workflow v5"}

        except Exception as rf_err:
            import random
            return {"skin_type": random.choice(["dry", "normal", "oily"]), "confidence": 0.0, "source": "Simulation"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def classify_product(product):
    name = product.get("name", "").lower()
    desc = product.get("description", "").lower()
    
    # 1. Specific brand/product overrides (First Priority)
    if "originote" in name or "originote" in desc:
        return "Cuci Muka" if "cleanser" in name else "Moisturizer"
    if "l'occitane" in name or "l’occitane" in name:
        return "Moisturizer"
    if "the ordinary" in name:
        return "Serum"
    if "somethinc" in name:
        if "saviour" in name or "saviour" in desc or "moisturizer" in desc or "moisturizer" in name:
            return "Moisturizer"
        return "Serum"
    if "hanasui" in name:
        if "serum" in name or "serum" in desc:
            return "Serum"
        return "Moisturizer"
    if "azarine" in name:
        if "sunscreen" in name or "sunscreen" in desc or "sunblock" in desc:
            return "Sunscreen"
        return "Moisturizer"
    if "cosrx" in name:
        if "cleanser" in name or "cleanser" in desc:
            return "Cuci Muka"
        return "Serum"
    if "la roche" in name:
        return "Moisturizer"
    if "derma angel" in name:
        return "Serum"
    if "haum" in name:
        return "Moisturizer"
    if "scora" in name:
        return "Moisturizer"
    if "sariayu" in name:
        return "Moisturizer"
    if "natur miracle" in name:
        return "Serum"
        
    # 2. Check name
    if any(k in name for k in ["cleanser", "wash", "facial foam", "pembersih", "facial gel", "exfoliating gel", "soap"]):
        return "Cuci Muka"
    if any(k in name for k in ["toner", "toning", "pads", "pad"]):
        return "Toner"
    if any(k in name for k in ["sunscreen", "sunblock", "uv shield", "spf"]):
        return "Sunscreen"
    if any(k in name for k in ["moisturizer", "moisturizing", "cream", "pelembap", "hydrator", "water cream", "night cream", "day cream", "mattifying cream"]):
        return "Moisturizer"
    if any(k in name for k in ["serum", "ampoule", "essence"]):
        return "Serum"
        
    # 3. Check description
    if any(k in desc for k in ["pembersih wajah", "facial wash", "facial foam", "mencuci wajah", "sabun wajah", "sabun muka"]):
        return "Cuci Muka"
    if any(k in desc for k in ["toner wajah", "toner eksfoliasi", "toning"]):
        return "Toner"
    if any(k in desc for k in ["sunscreen", "sunblock", "uv shield", "melindungi dari sinar matahari"]):
        return "Sunscreen"
    if any(k in desc for k in ["pelembap wajah", "krim pelembap", "moisturizer", "menjaga kelembapan", "kelembapan ekstra", "water cream"]):
        return "Moisturizer"
        
    return "Serum"

@app.get("/recommendations/{skin_type}")
async def get_recommendations(skin_type: str, request: Request):
    all_products = load_products()
    ingredients_master = load_ingredients_master()["ingredients"]
    
    if not all_products:
        return {"message": "Tidak ada produk dalam database", "data": []}

    results = []
    
    for p in all_products:
        p_ingredients = p.get("ingredients", [])
        product_ingredient_weights = []
        details = []
        for ing_name in p_ingredients:
            master_ing = next((i for i in ingredients_master if i["name"] == ing_name), None)
            if master_ing:
                weight = master_ing["weights"].get(skin_type.lower(), 1)
                product_ingredient_weights.append(weight)
                details.append({"ingredient": ing_name, "weight": weight})
        
        if not product_ingredient_weights:
            s_i = 1.0
        else:
            n = len(product_ingredient_weights)
            s_i = np.prod(np.power(product_ingredient_weights, 1/n))
            
        s_i = s_i * (p.get("rating", 1)**0.2) * (p.get("price", 100000)**-0.1)
        
        image_url = p.get("image", "")
        base_url = str(request.base_url).rstrip("/")
        if image_url.startswith("/"):
            image_url = f"{base_url}{image_url}"

        results.append({
            **p,
            "image": image_url,
            "wp_score": float(s_i),
            "calculation_details": details
        })

    # Sort globally by WP score
    results_sorted = sorted(results, key=lambda x: x["wp_score"], reverse=True)

    # Classify and group into steps
    steps_definition = [
        {
            "step": "Cuci Muka",
            "description": "Langkah pertama untuk membersihkan kotoran dan sebum tanpa merusak barrier kulit."
        },
        {
            "step": "Toner",
            "description": "Menyeimbangkan pH kulit setelah mencuci muka dan menyiapkan kulit untuk langkah berikutnya."
        },
        {
            "step": "Serum",
            "description": "Konsentrat bahan aktif yang menargetkan masalah kulit tertentu secara mendalam."
        },
        {
            "step": "Moisturizer",
            "description": "Mengunci kelembapan dan menghidrasi kulit agar tetap kenyal serta memperkuat skin barrier."
        },
        {
            "step": "Sunscreen",
            "description": "Melindungi kulit dari paparan sinar UV matahari yang berbahaya (gunakan pada siang hari)."
        }
    ]

    grouped_data = {item["step"]: [] for item in steps_definition}
    for r in results_sorted:
        cat = classify_product(r)
        if cat in grouped_data:
            grouped_data[cat].append(r)

    # Normalize within each step
    for step_name, products_in_step in grouped_data.items():
        step_total_s = sum(p["wp_score"] for p in products_in_step)
        for p in products_in_step:
            p["wp_score"] = p["wp_score"] / step_total_s if step_total_s > 0 else 0

    # Build final steps list
    final_steps = []
    for step_def in steps_definition:
        final_steps.append({
            "step": step_def["step"],
            "description": step_def["description"],
            "products": grouped_data[step_def["step"]]
        })

    return {
        "skin_type": skin_type,
        "data": final_steps
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
