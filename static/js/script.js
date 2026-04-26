document.addEventListener('DOMContentLoaded', function() {
    
    // Handler untuk Form Fuzzy (Triage)
    const fuzzyForm = document.getElementById('fuzzyForm');
    if (fuzzyForm) {
        fuzzyForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const btn = fuzzyForm.querySelector('button');
            const originalText = btn.innerText;
            btn.innerText = 'Memproses...';
            btn.disabled = true;

            const data = {
                suhu: document.getElementById('suhu').value,
                detak: document.getElementById('detak').value,
                tensi: document.getElementById('tensi').value
            };

            try {
                const response = await fetch('/api/fuzzy', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if(response.ok) {
                    document.getElementById('resSkor').innerText = result.skor;
                    document.getElementById('resKategori').innerText = result.kategori;
                    
                    let inter = "Kondisi pasien berada pada tahap yang aman.";
                    let color = "var(--success)";
                    
                    if(result.skor >= 30 && result.skor < 65) {
                        inter = "Pasien membutuhkan penanganan medis secepatnya (Urgent), namun bukan prioritas utama.";
                        color = "var(--warning)";
                    } else if (result.skor >= 65) {
                        inter = "Kritis! Pasien harus segera masuk ke ruang Resusitasi atau ditangani dokter IGD sekarang juga.";
                        color = "var(--danger)";
                    }

                    document.getElementById('resInterpretasi').innerText = inter;
                    document.getElementById('resKategori').style.color = color;
                    
                    document.getElementById('fuzzyResult').classList.remove('hidden');
                } else {
                    alert('Terjadi kesalahan: ' + result.error);
                }
            } catch (err) {
                alert('Gagal menghubungi server.');
            } finally {
                btn.innerText = originalText;
                btn.disabled = false;
            }
        });
    }

    // Handler untuk Form Pakar Mental Health
    const pakarForm = document.getElementById('pakarForm');
    if (pakarForm) {
        pakarForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            // Ambil semua checkbox yang dicentang
            const checkedBoxes = document.querySelectorAll('input[name="gejala"]:checked');
            const gejala = Array.from(checkedBoxes).map(cb => cb.value);

            if (gejala.length === 0) {
                alert("Silakan pilih minimal 1 gejala.");
                return;
            }

            const btn = pakarForm.querySelector('button');
            const originalText = btn.innerText;
            btn.innerText = 'Mendiagnosa...';
            btn.disabled = true;

            try {
                const response = await fetch('/api/pakar', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ gejala: gejala })
                });
                
                const result = await response.json();
                
                if(response.ok) {
                    document.getElementById('pakPenyakit').innerText = result.penyakit;
                    document.getElementById('pakPersen').innerText = result.persentase + '%';
                    document.getElementById('pakPesan').innerText = result.pesan;
                    
                    const detailList = document.getElementById('pakDetailList');
                    detailList.innerHTML = '';
                    result.detail.forEach(item => {
                        const li = document.createElement('li');
                        li.innerHTML = `<span>${item.penyakit}</span> <strong>${item.persentase}%</strong>`;
                        detailList.appendChild(li);
                    });

                    document.getElementById('pakarResult').classList.remove('hidden');
                } else {
                    alert('Terjadi kesalahan');
                }
            } catch (err) {
                alert('Gagal menghubungi server.');
            } finally {
                btn.innerText = originalText;
                btn.disabled = false;
            }
        });
    }

});
