"""
WEB CRAWLER UNTUK RISET (DEEP SCRAPING)
=======================================
Cara pakai:
  1. Install dulu: pip install requests beautifulsoup4
  2. Jalankan:     python web_scraper.py

Fitur:
  - Mengambil semua teks bersih dari sebuah halaman (tanpa script/style)
  - Mengambil Meta Description & Title
  - Menelusuri semua link internal secara otomatis
  - Menyimpan data dalam format JSON
"""

import requests
import json
from bs4 import BeautifulSoup
from collections import deque
from urllib.parse import urljoin, urlparse
import time

# ─── KONFIGURASI ──────────────────────────────────────────────────────────────

# Ganti dengan URL awal yang ingin diriset
START_URL = "https://www.abc.id/"

# Batas maksimal halaman yang ingin di-scrape untuk menghindari proses tanpa akhir
MAX_PAGES = 50 

OUTPUT_JSON = "abc.json"

# ─── FUNGSI UTAMA ─────────────────────────────────────────────────────────────

def get_domain(url):
    """Mengambil nama domain dari sebuah URL (misal: order.idwebhost.com)"""
    return urlparse(url).netloc

def clean_html_text(soup):
    """Menghapus tag script, style, dan elemen tak terlihat lainnya sebelum mengambil teks"""
    for element in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        element.decompose()
    
    # Ambil teks dan bersihkan whitespace berlebih
    text = soup.get_text(separator=' ', strip=True)
    # Hapus spasi ganda
    text = ' '.join(text.split())
    return text

def scrape_page(url):
    """Fungsi untuk mengambil data spesifik dari satu halaman"""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        # Jika bukan 200 OK (misal 404), lewati
        if response.status_code != 200:
            return None, []
        
        # Hanya parse jika kontennya adalah HTML
        if 'text/html' not in response.headers.get('Content-Type', ''):
            return None, []
            
    except Exception as e:
        print(f"  [!] Gagal mengakses {url}: {e}")
        return None, []

    soup = BeautifulSoup(response.text, "html.parser")
    
    # 1. Ekstrak Metadata
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    description = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else ""
    
    # 2. Cari Semua Link di halaman ini SEBELUM menghapus nav/footer
    links = []
    for a_tag in soup.find_all('a', href=True):
        href = a_tag.get('href')
        if not href:
            continue
            
        # Ubah relative link menjadi absolute link
        absolute_url = urljoin(url, href)
        # Hapus bagian fragment/hash agar tidak dihitung sebagai halaman berbeda
        absolute_url = absolute_url.split('#')[0]
        links.append(absolute_url)
        
    # 3. Ekstrak Teks Bersih (Ini akan menghancurkan tag nav/footer dari objek soup)
    content = clean_html_text(soup)

    data_halaman = {
        "url": url,
        "title": title,
        "description": description,
        "content_length": len(content),
        "content": content
    }
    
    return data_halaman, links

def crawl(start_url, max_pages):
    print(f"🚀 Memulai Web Crawler untuk Riset...")
    print(f"📍 URL Awal: {start_url}")
    print(f"⚙️ Maksimal Halaman: {max_pages}\n")

    target_domain = get_domain(start_url)
    print(f"🔒 Terkunci pada domain: {target_domain}")
    
    queue = deque([start_url])
    visited = set([start_url])
    
    hasil_data = []
    halaman_diproses = 0

    while queue and halaman_diproses < max_pages:
        current_url = queue.popleft()
        
        print(f"[{halaman_diproses + 1}/{max_pages}] Mengunjungi: {current_url}")
        
        data_halaman, link_ditemukan = scrape_page(current_url)
        
        if data_halaman:
            hasil_data.append(data_halaman)
            halaman_diproses += 1
            print(f"  ✓ Berhasil mengambil data (Teks: {data_halaman['content_length']} karakter)")
            
            # Masukkan link baru ke dalam antrean
            for link in link_ditemukan:
                # Syarat link ditambahkan: 
                # 1. Belum pernah dikunjungi / masuk antrean
                # 2. Domainnya sama dengan target_domain (Internal Link)
                # 3. Merupakan protokol HTTP/HTTPS (bukan mailto:, javascript:, dll)
                if link not in visited and get_domain(link) == target_domain and link.startswith('http'):
                    visited.add(link)
                    queue.append(link)
        
        # Jeda sedikit agar tidak membebani server tujuan
        time.sleep(1)

    return hasil_data

def simpan_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\n💾 Total {len(data)} halaman berhasil disimpan ke {filename}")

# ─── JALANKAN ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    start_time = time.time()
    
    semua_data = crawl(START_URL, MAX_PAGES)
    
    if semua_data:
        simpan_json(semua_data, OUTPUT_JSON)
        
        # Tampilkan ringkasan
        print("\n📋 Ringkasan Hasil:")
        for item in semua_data[:5]:
            judul = item['title'][:50] + ("..." if len(item['title']) > 50 else "")
            print(f"  - {item['url']} -> {judul}")
        if len(semua_data) > 5:
            print(f"  ... dan {len(semua_data) - 5} halaman lainnya.")
    else:
        print("\n⚠️ Tidak ada data yang berhasil diambil.")
        
    waktu_eksekusi = round(time.time() - start_time, 2)
    print(f"\n⏱️ Waktu eksekusi: {waktu_eksekusi} detik")