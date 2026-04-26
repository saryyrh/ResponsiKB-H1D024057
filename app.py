import pymysql
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# =======================================================
# INIT APP & DB
# =======================================================
app = Flask(__name__)

# Coba buat database otomatis kalau belum ada (Asumsi XAMPP MySQL / local MySQL)
try:
    conn = pymysql.connect(host='localhost', user='root', password='')
    conn.cursor().execute('CREATE DATABASE IF NOT EXISTS klinik_cerdas')
    conn.close()
except Exception as e:
    print("Gagal membuat database otomatis, pastikan MySQL nyala:", e)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/klinik_cerdas'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'klinik_cerdas_super_secret'

db = SQLAlchemy(app)

# =======================================================
# MODELS (DATABASE)
# =======================================================
class Pasien(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    usia = db.Column(db.Integer, nullable=False)
    jenis_kelamin = db.Column(db.String(20))
    # Relasi
    fuzzy_histories = db.relationship('FuzzyHistory', backref='pasien', lazy=True)
    pakar_histories = db.relationship('PakarHistory', backref='pasien', lazy=True)

class FuzzyHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pasien_id = db.Column(db.Integer, db.ForeignKey('pasien.id'), nullable=False)
    suhu = db.Column(db.Float)
    detak = db.Column(db.Float)
    tensi = db.Column(db.Float)
    spo2 = db.Column(db.Float)
    gcs = db.Column(db.Integer)
    hasil_skor = db.Column(db.Float)
    hasil_kategori = db.Column(db.String(50))
    tanggal = db.Column(db.DateTime, default=datetime.now)

class PakarHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pasien_id = db.Column(db.Integer, db.ForeignKey('pasien.id'), nullable=False)
    diagnosis_utama = db.Column(db.String(100))
    skor_utama = db.Column(db.Float)
    level = db.Column(db.String(50))
    tanggal = db.Column(db.DateTime, default=datetime.now)

with app.app_context():
    db.create_all()


# =======================================================
# MODULE 1: SISTEM FUZZY (TRIAGE PASIEN) v2.0
# =======================================================

def trap_mf(x, a, b, c, d):
    if x <= a or x >= d: return 0.0
    if a < x < b: return (x - a) / (b - a)
    if b <= x <= c: return 1.0
    if c < x < d: return (d - x) / (d - c)
    return 0.0

def tri_mf(x, a, b, c):
    return trap_mf(x, a, b, b, c)

# Fuzzifikasi Tambahan: SpO2, GCS, Usia (Faktor resiko tambahan)
def fuzzify_spo2(x):
    return {
        'hipoksia': trap_mf(x, 0, 0, 85, 90),
        'kurang': tri_mf(x, 88, 92, 95),
        'normal': trap_mf(x, 93, 96, 100, 100)
    }

def fuzzify_gcs(x):
    return {
        'koma': trap_mf(x, 0, 0, 3, 8),
        'apatis': tri_mf(x, 7, 10, 13),
        'sadar': trap_mf(x, 12, 14, 15, 15)
    }

def fuzzify_usia(x):
    return {
        'muda': trap_mf(x, 0, 0, 30, 45),
        'paruh_baya': tri_mf(x, 40, 50, 60),
        'lansia': trap_mf(x, 55, 65, 150, 150) # Lebih rentan
    }

def fuzzify_suhu(x):
    return {
        'dingin': trap_mf(x, 0, 0, 35, 36.5),
        'normal': tri_mf(x, 36, 37, 38),
        'panas': trap_mf(x, 37.5, 39, 50, 50)
    }

def fuzzify_detak(x):
    return {
        'rendah': trap_mf(x, 0, 0, 50, 60),
        'normal': tri_mf(x, 55, 80, 105),
        'tinggi': trap_mf(x, 100, 110, 200, 200)
    }

def fuzzify_tensi(x):
    return {
        'rendah': trap_mf(x, 0, 0, 80, 90),
        'normal': tri_mf(x, 85, 110, 125),
        'tinggi': trap_mf(x, 120, 140, 300, 300)
    }

def output_mf(kategori, x):
    if kategori == 'ringan': return trap_mf(x, 0, 0, 30, 40)
    if kategori == 'sedang': return tri_mf(x, 30, 50, 70)
    if kategori == 'berat': return trap_mf(x, 60, 80, 100, 100)
    return 0.0

def ews_alert(suhu, detak, tensi, spo2, gcs):
    alerts = []
    if detak > 130 and tensi < 90:
        alerts.append("⚠️ Risiko Syok Kardiogenik / Sepsis (Detak Jantung Tinggi + Tensi Drop)")
    if spo2 < 90:
        alerts.append("⚠️ Hipoksia (Kekurangan Oksigen Berbahaya)")
    if gcs <= 8:
        alerts.append("⚠️ Penurunan Kesadaran Berat (Pasien Koma/Kritis)")
    if suhu > 40:
        alerts.append("⚠️ Hiperpireksia (Potensi Kejang)")
    return alerts

def hitung_triage_fuzzy(suhu, detak, tensi, spo2, gcs, usia):
    # Fuzzifikasi
    f_suhu = fuzzify_suhu(suhu)
    f_detak = fuzzify_detak(detak)
    f_tensi = fuzzify_tensi(tensi)
    f_spo2 = fuzzify_spo2(spo2)
    f_gcs = fuzzify_gcs(gcs)
    f_usia = fuzzify_usia(usia)
    
    # Inferensi yang di-update dengan variabel baru
    # Rule 1: Semua Normal -> Ringan
    r1 = min(f_suhu['normal'], f_detak['normal'], f_tensi['normal'], f_spo2['normal'], f_gcs['sadar'])
    
    # Rule 2: GCS apatis ATAU SpO2 Kurang -> Sedang
    r2 = max(f_gcs['apatis'], f_spo2['kurang'])
    
    # Rule 3: Parameter vitals agak tidak normal dan Pasien Lansia -> Sedang/Berat
    r3 = min(f_usia['lansia'], max(f_suhu['panas'], f_detak['tinggi'], f_tensi['tinggi']))
    
    # Rule 4: Kondisi ekstrem (GCS koma ATAU SpO2 hipoksia ATAU syok) -> Berat
    r4 = max(f_gcs['koma'], f_spo2['hipoksia'], min(f_tensi['rendah'], f_detak['tinggi']))
    
    out_ringan = r1
    out_sedang = max(r2, r3)
    out_berat = max(r4, r3) # Lansia dengan vital abnormal cenderung ke berat juga
    
    # Defuzzifikasi
    pembilang, penyebut = 0.0, 0.0
    for i in range(0, 101):
        mf_r = min(out_ringan, output_mf('ringan', i))
        mf_s = min(out_sedang, output_mf('sedang', i))
        mf_b = min(out_berat, output_mf('berat', i))
        
        max_v = max(mf_r, mf_s, mf_b)
        pembilang += i * max_v
        penyebut += max_v
        
    hasil_centroid = pembilang / penyebut if penyebut != 0 else 0
    
    kategori = "Ringan (Non-Urgent)"
    tindakan = "Rawat Jalan / Poliklinik Biasa"
    if 30 <= hasil_centroid < 65:
        kategori = "Sedang (Urgent)"
        tindakan = "Observasi di ruang rawat sementara (Tindakan dalam 30-60 menit)"
    elif hasil_centroid >= 65:
        kategori = "Berat (Kritis / Emergency)"
        tindakan = "Langsung masuk IGD / Ruang Resusitasi (Tindakan Segera!)"
        
    if penyebut == 0:
        hasil_centroid = 0
        kategori = "Aman"
        tindakan = "Pasien dalam kondisi sehat"

    return {
        'skor': round(hasil_centroid, 2),
        'kategori': kategori,
        'tindakan': tindakan,
        'alerts': ews_alert(suhu, detak, tensi, spo2, gcs),
        'mf_values': {
            'suhu': f_suhu,
            'detak': f_detak,
            'tensi': f_tensi,
            'spo2': f_spo2,
            'gcs': f_gcs
        }
    }


# =======================================================
# MODULE 2: SISTEM PAKAR (KESEHATAN MENTAL) v2.0
# =======================================================

def diagnosa_mental(gejala_user, durasi_minggu):
    # KB: Bobot CF per gejala
    kb_gejala = {
        'G1': {'nama': 'Merasa sedih berkepanjangan', 'cf': 0.8, 'penyakit': ['Depresi', 'Bipolar']},
        'G2': {'nama': 'Kehilangan minat (Anhedonia)', 'cf': 0.7, 'penyakit': ['Depresi']},
        'G3': {'nama': 'Insomnia / Sulit tidur', 'cf': 0.6, 'penyakit': ['Depresi', 'Anxiety', 'Bipolar']},
        'G4': {'nama': 'Khawatir berlebihan (Overthinking)', 'cf': 0.8, 'penyakit': ['Anxiety', 'OCD']},
        'G5': {'nama': 'Jantung berdebar / Panic attack', 'cf': 0.9, 'penyakit': ['Anxiety']},
        'G6': {'nama': 'Mood swing ekstrem', 'cf': 0.9, 'penyakit': ['Bipolar']},
        'G7': {'nama': 'Pikiran obsesif berulang', 'cf': 0.8, 'penyakit': ['OCD']},
        'G8': {'nama': 'Melakukan tindakan repetitif (cuci tangan, cek pintu)', 'cf': 0.9, 'penyakit': ['OCD']},
        'G9': {'nama': 'Merasa tidak berharga / bersalah', 'cf': 0.8, 'penyakit': ['Depresi']},
        'G10': {'nama': 'Energi berlebihan drastis (Mania)', 'cf': 0.8, 'penyakit': ['Bipolar']}
    }
    
    # Pengaruh durasi terhadap CF
    # < 1 minggu = CF * 0.5 (Gejala sementara)
    # 1-2 minggu = CF * 0.8 (Gejala mulai menetap)
    # > 2 minggu = CF * 1.0 (Valid kriteria DSM-5 untuk depresi dll)
    durasi_multiplier = 1.0
    if durasi_minggu == '<1': durasi_multiplier = 0.5
    elif durasi_minggu == '1-2': durasi_multiplier = 0.8
    elif durasi_minggu == '>2': durasi_multiplier = 1.0

    penyakit_cf = {'Depresi': 0.0, 'Anxiety': 0.0, 'Bipolar': 0.0, 'OCD': 0.0}
    
    def kombinasi_cf(lama, baru):
        return lama + baru * (1 - lama)

    for g in gejala_user:
        if g in kb_gejala:
            # Hitung CF aktual gejala ini
            cf_aktual = kb_gejala[g]['cf'] * durasi_multiplier
            
            # Update CF semua penyakit yang terkait
            for p in kb_gejala[g]['penyakit']:
                penyakit_cf[p] = kombinasi_cf(penyakit_cf[p], cf_aktual)
                
    # Format hasil
    hasil = [{'penyakit': k, 'persentase': round(v * 100, 1)} for k, v in penyakit_cf.items()]
    hasil.sort(key=lambda x: x['persentase'], reverse=True)
    
    tertinggi = hasil[0]['persentase']
    
    # Screening Level
    level = "Ringan"
    rekomendasi = ["Coba tidur teratur", "Kurangi overthinking", "Mulai Journaling", "Lakukan relaksasi/meditasi ringan"]
    risk_alert = None
    
    if tertinggi >= 80:
        level = "Berat"
        rekomendasi = ["Sangat disarankan ke Psikolog/Psikiater", "Jangan memendam masalah sendiri", "Hubungi layanan krisis jika ada pikiran melukai diri"]
        risk_alert = "⚠️ Terdeteksi gejala berat. Segera konsultasikan ke profesional medis."
    elif tertinggi >= 50:
        level = "Sedang"
        rekomendasi = ["Pertimbangkan konseling", "Bicarakan dengan orang terpercaya", "Batasi pemicu stres (sosial media, pekerjaan)"]

    if tertinggi == 0:
         return {'penyakit': 'Sehat', 'persentase': 0, 'detail': hasil, 'level': 'Aman', 'rekomendasi': [], 'alert': None}

    return {
        'penyakit': hasil[0]['penyakit'],
        'persentase': tertinggi,
        'detail': hasil, # Multi-diagnosis ranking
        'level': level,
        'rekomendasi': rekomendasi,
        'alert': risk_alert
    }

# =======================================================
# FLASK ROUTES (ENDPOINT WEB)
# =======================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/fuzzy')
def fuzzy():
    return render_template('fuzzy.html')

@app.route('/pakar')
def pakar():
    return render_template('pakar.html')

@app.route('/edukasi')
def edukasi():
    return render_template('edukasi.html')

@app.route('/profil', methods=['GET', 'POST'])
def profil():
    if request.method == 'POST':
        nama = request.form.get('nama')
        usia = request.form.get('usia')
        jk = request.form.get('jenis_kelamin')
        
        # Cek apakah profil dengan nama tersebut sudah ada
        p = Pasien.query.filter_by(nama=nama).first()
        if not p:
            p = Pasien(nama=nama, usia=usia, jenis_kelamin=jk)
            db.session.add(p)
            db.session.commit()
            
        session['pasien_id'] = p.id
        session['pasien_nama'] = p.nama
        return redirect(url_for('index'))
        
    return render_template('profil.html')

@app.route('/history')
def history():
    pid = session.get('pasien_id')
    if not pid:
        # Jika belum isi profil, arahkan ke halaman profil
        return redirect(url_for('profil'))
        
    p = Pasien.query.get(pid)
    fuzzy_hist = FuzzyHistory.query.filter_by(pasien_id=pid).order_by(FuzzyHistory.tanggal.desc()).all()
    pakar_hist = PakarHistory.query.filter_by(pasien_id=pid).order_by(PakarHistory.tanggal.desc()).all()
    
    return render_template('history.html', f_hist=fuzzy_hist, p_hist=pakar_hist, pasien=p)

@app.route('/api/fuzzy', methods=['POST'])
def api_fuzzy():
    data = request.json
    try:
        suhu = float(data.get('suhu', 37))
        detak = float(data.get('detak', 80))
        tensi = float(data.get('tensi', 120))
        spo2 = float(data.get('spo2', 98))
        gcs = int(data.get('gcs', 15))
        usia = int(data.get('usia', 30))
        
        hasil = hitung_triage_fuzzy(suhu, detak, tensi, spo2, gcs, usia)
        
        # Simpan ke DB dengan session ID
        pid = session.get('pasien_id', 1) # Fallback ke id 1 (Guest)
        fh = FuzzyHistory(
            pasien_id=pid, suhu=suhu, detak=detak, tensi=tensi, spo2=spo2, gcs=gcs,
            hasil_skor=hasil['skor'], hasil_kategori=hasil['kategori']
        )
        db.session.add(fh)
        db.session.commit()
        
        return jsonify(hasil)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/pakar', methods=['POST'])
def api_pakar():
    data = request.json
    gejala = data.get('gejala', [])
    durasi = data.get('durasi', '<1')
    
    try:
        hasil = diagnosa_mental(gejala, durasi)
        
        # =======================================================
        # FITUR HOLISTIK (INTEGRASI 2 SISTEM)
        # =======================================================
        pid = session.get('pasien_id', 1)
        last_fuzzy = FuzzyHistory.query.filter_by(pasien_id=pid).order_by(FuzzyHistory.tanggal.desc()).first()
        if last_fuzzy:
            if last_fuzzy.hasil_skor >= 65:
                holistik_msg = f"⚠️ [Holistik] Kondisi medis fisik Anda tercatat kritis (Skor Triage: {last_fuzzy.hasil_skor}). Penyakit fisik kronis sangat mempengaruhi beban mental Anda."
                if hasil['alert']: hasil['alert'] += " " + holistik_msg
                else: hasil['alert'] = holistik_msg
            elif last_fuzzy.hasil_skor >= 30:
                holistik_msg = f"💡 [Holistik] Terdapat keluhan fisik pada riwayat Anda. Nyeri atau penyakit fisik seringkali memicu stres dan kecemasan tambahan."
                if hasil['alert']: hasil['alert'] += " " + holistik_msg
                else: hasil['alert'] = holistik_msg

        # Simpan ke DB
        if hasil['persentase'] > 0:
            ph = PakarHistory(
                pasien_id=pid, diagnosis_utama=hasil['penyakit'], 
                skor_utama=hasil['persentase'], level=hasil['level']
            )
            db.session.add(ph)
            db.session.commit()
            
        return jsonify(hasil)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)
