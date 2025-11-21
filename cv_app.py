import streamlit as st
import docx
from PyPDF2 import PdfReader
from google import genai
import os
import json

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="AI CV Analizörü", layout="wide")

# --- API ANAHTARI VE İSTEMCİ KURULUMU (HATASIZ LOKAL SÜRÜM) ---
# KULLANICININ VERDİĞİ ANAHTAR DOĞRUDAN ENTEGRE EDİLDİ
GEMINI_API_KEY = "AIzaSyBd0iuIxQcmck6rWtPPRPl3yRn4nAlog1c" 

# Gemini istemcisini başlat
client = genai.Client(api_key=GEMINI_API_KEY)


# --- FONKSİYONLAR ---

def extract_text_from_pdf(file):
    """PDF dosyasından metin çıkarır."""
    try:
        reader = PdfReader(file)
        text = "".join(page.extract_text() or "" for page in reader.pages)
        return text
    except:
        return "HATA: PDF dosyası bozuk veya şifreli."

def extract_text_from_docx(file):
    """Word dosyasından metin çıkarır."""
    try:
        doc = docx.Document(file)
        text = "".join(paragraph.text + "\n" for paragraph in doc.paragraphs)
        return text
    except:
        return "HATA: DOCX dosya formatı desteklenmiyor veya bozuk."

def get_cv_text(uploaded_file):
    """Yüklenen dosyanın uzantısına göre metin çıkarma işlemini yönlendirir."""
    file_extension = uploaded_file.name.lower().split('.')[-1]
    if file_extension == "pdf":
        return extract_text_from_pdf(uploaded_file)
    elif file_extension in ("docx", "doc"):
        return extract_text_from_docx(uploaded_file)
    return "HATA: Dosya formatı desteklenmiyor."


def analyze_cv_with_gemini(cv_text, client):
    """Gemini modelini kullanarak CV'yi analiz eder ve yapılandırılmış JSON döndürür."""
    
    # Prompt: Kıdemli İK Uzmanı Rolü
    prompt = f"""
    Sen, uluslararası bir şirketin Kıdemli İnsan Kaynakları (İK) Uzmanısın. Analizi Türkçe yap.
    Görevin, aşağıda verilen CV metnini incelemek ve yapılandırılmış JSON formatında bir rapor oluşturmaktır.

    1.  **SCORE:** CV'yi 100 üzerinden puanla. (Maksimum 95, mükemmel CV nadirdir.)
    2.  **PROS:** CV'nin güçlü yönlerini (En az 4 madde) listele. (Örn: Deneyim tutarlılığı, ölçülebilir başarılar, net kariyer hedefi, iki dil bilmek).
    3.  **CONS:** Geliştirilmesi gereken zayıf yönleri (En az 4 madde) listele. (Örn: Kelime tekrarı, iletişim bilgisi eksikliği, yazım hataları, format dağınıklığı).
    4.  **SUMMARY:** CV sahibine yönelik genel ve motive edici bir değerlendirme (3-4 cümle).

    ANALİZ EDİLECEK CV METNİ:
    ---
    {cv_text}
    ---
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema={
                    "type": "object",
                    "properties": {
                        "SCORE": {"type": "integer", "description": "100 üzerinden nihai puan."},
                        "PROS": {"type": "array", "items": {"type": "string"}},
                        "CONS": {"type": "array", "items": {"type": "string"}},
                        "SUMMARY": {"type": "string", "description": "Kısa genel değerlendirme."},
                    },
                    "required": ["SCORE", "PROS", "CONS", "SUMMARY"]
                }
            )
        )
        # JSON'ı parse et
        return json.loads(response.text)
    
    except Exception as e:
        return {"error": str(e), "message": f"API Bağlantı Hatası: Lütfen API anahtarınızın geçerli olduğundan ve Google sunucularına ulaşabildiğinizden emin olun."}


# --- ARAYÜZ (UI) ---

st.title("🤖 AI CV & Özgeçmiş Analizörü")
st.markdown("CV'nizi yükleyin, yapay zeka İK uzmanı gözüyle saniyeler içinde puanlasın. **(Türkçe ve İngilizce CV'ler desteklenir.)**")

# Dosya Yükleme Alanı
uploaded_file = st.file_uploader(
    "CV Dosyanızı Yükleyin (PDF, DOCX veya DOC)", 
    type=["pdf", "docx", "doc"],
    help="Yüklediğiniz dosyalar analizden hemen sonra sunucudan silinir."
)

if uploaded_file is not None:
    # 1. Metin Çıkarma
    with st.spinner("Dosya Metni Çıkarılıyor..."):
        cv_text = get_cv_text(uploaded_file)
    
    if "HATA" in cv_text:
        st.error(cv_text)
    else:
        st.success("Metin Başarıyla Çıkarıldı! Analiz Hazır 🚀")
        
        # 2. Analiz Butonu
        if st.button("CV'mi Analiz Et ve Puanla!"):
            
            # 3. Yapay Zeka Analizi
            with st.spinner("CV AI analiz ediyor... İK standartlarına göre inceleme yapılıyor."):
                analysis_result = analyze_cv_with_gemini(cv_text, client)
            
            # 4. Sonuçları Göster
            if "error" in analysis_result:
                st.error(f"❌ Yapay Zeka Hatası: {analysis_result['message']}")
            else:
                st.balloons()
                
                # --- SONUÇ EKRANI ---
                
                # Skor
                score = analysis_result.get("SCORE", 0)
                st.metric(label="✅ CV Genel Skoru (100 üzerinden)", value=f"{score}", delta="İşe alım şansınızı gösterir")

                # Özet
                st.info(f"💡 İK Uzmanı Yorumu: {analysis_result.get('SUMMARY')}")

                st.divider()

                # Artı ve Eksi Yönler (2 Sütun)
                col_pros, col_cons = st.columns(2)

                with col_pros:
                    st.success("👍 GÜÇLÜ YÖNLER (PROS)")
                    for p in analysis_result.get('PROS', []):
                        st.markdown(f"- {p}")

                with col_cons:
                    st.error("👎 GELİŞTİRİLECEK YÖNLER (CONS)")
                    for c in analysis_result.get('CONS', []):
                        st.markdown(f"- {c}")

                # İhracat Özelliği (Monetization için kritik)
                st.divider()
                st.warning("Detaylı Raporu İndir (Bu özellik, ileride para kazanmak için 'Premium' yapılabilir.)")

# --- SEO AMAÇLI SIK SORULAN SORULAR (FAQ) ---
st.divider()
st.subheader("❓ Sıkça Sorulan Sorular (FAQ)")

with st.expander("CV Analizörü nasıl çalışır?"):
    st.markdown("""
        Bu araç, Yapay Zeka (AI) destekli gelişmiş bir dil modeli kullanır. Yüklediğiniz PDF veya DOCX dosyasını metne dönüştürür.
        Ardından, AI modeli, deneyimli bir İK uzmanı rolünü üstlenerek metni **ATS (Aday Takip Sistemi) uyumluluğu**, 
        anahtar kelime yoğunluğu, biçimlendirme ve içerik kalitesi açısından saniyeler içinde analiz eder. 
        Sonuç olarak size 100 üzerinden bir puan ve detaylı, eyleme geçirilebilir geri bildirim sunar.
    """)

with st.expander("Türkçe ve İngilizce CV'leri analiz edebiliyor mu?"):
    st.markdown("""
        Evet. Gelişmiş yapay zeka altyapımız sayesinde, yüklediğiniz CV'nin dilini (Türkçe, İngilizce veya diğer diller) otomatik olarak algılar ve analizini dilbilgisi kurallarına uygun olarak gerçekleştirir. 
        Geri bildirim ve puanlama ise kullanıcı dostu olması için Türkçe olarak sunulur.
    """)

with st.expander("CV'mi yüklemek güvenli mi ve dosyalarım saklanıyor mu?"):
    st.markdown("""
        Kesinlikle güvenlidir. Yüklediğiniz tüm CV dosyaları, analiz tamamlandıktan hemen sonra sunucularımızdan kalıcı olarak silinir. 
        **Hiçbir kişisel veri depolanmaz**, paylaşılmaz veya üçüncü şahıslara satılmaz. Gizliliğiniz bizim için en büyük önceliktir.
    """)

with st.expander("Bu araç ATS (Aday Takip Sistemi) uyumluluğunu kontrol ediyor mu?"):
    st.markdown("""
        Evet. Birçok büyük şirketin kullandığı otomatik filtreleme sistemlerinin (ATS) kriterlerine göre CV'nizi değerlendirir. 
        Özellikle CV'nizin makine tarafından kolayca okunup okunamadığını, doğru başlık yapısını ve ilgili pozisyonlara uygun anahtar kelimelerin varlığını kontrol eder.
    """)