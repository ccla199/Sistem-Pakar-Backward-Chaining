
import streamlit as st
import pandas as pd
import re

st.set_page_config(
    page_title="Sistem Pakar Kemandirian Anak ASD",
    page_icon="🧩",
    layout="wide"
)


# =====================================
# MEMUAT CSS
# =====================================

def load_css():
    try:
        with open("style.css", "r", encoding="utf-8") as file:
            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )
    except FileNotFoundError:
        pass


load_css()


# =====================================
# JUDUL APLIKASI
# =====================================

st.title("🧩 Sistem Pakar Kemandirian Anak dengan ASD")
st.subheader("Metode Backward Chaining")

st.write(
    "Sistem ini digunakan untuk mengklasifikasikan "
    "tingkat kemandirian anak dengan ASD berdasarkan "
    "aktivitas sehari-hari."
)

st.divider()


# =====================================
# DATA AKTIVITAS DAN TAHAPAN
# =====================================

data_aktivitas = {
    "Eating": [
        ("A01", "Washing hands"),
        ("A02", "Picking up a plate and spoon"),
        ("A03", "Taking the lunch box"),
        ("A04", "Preparing the food"),
        ("A05", "Opening the lunch box"),
        ("A06", "Reciting a prayer before eating"),
        ("A07", "Putting the food into the mouth"),
        ("A08", "Returning the plate and spoon back"),
        ("A09", "Closing the lunch box")
    ],

    "Drinking": [
        ("B01", "Picking up the glass"),
        ("B02", "Picking up the bottle"),
        ("B03", "Pouring the water"),
        ("B04", "Opening the bottle"),
        ("B05", "Drinking the water"),
        ("B06", "Putting the glass back"),
        ("B07", "Closing the bottle")
    ],

    "Brushing Teeth": [
        ("C01", "Picking up the toothbrush"),
        ("C02", "Picking up the toothpaste"),
        ("C03", "Taking water for rinsing"),
        ("C04", "Putting toothpaste on the toothbrush"),
        ("C05", "Brushing the teeth"),
        ("C06", "Rinsing the mouth until clean"),
        ("C07", "Washing the toothbrush"),
        ("C08", "Returning the toothbrush back")
    ],

    "Dressing": [
        ("D01", "Picking up the shirt"),
        ("D02", "Putting the head first through the main opening of the shirt"),
        ("D03", "Putting the arms through the sleeves"),
        ("D04", "Straightening the shirt")
    ],

    "Taking Off Clothes": [
        ("E01", "Lifting the shirt up to the chest"),
        ("E02", "Pulling the shirt over the head"),
        ("E03", "Taking off the shirt"),
        ("E04", "Putting the shirt into the laundry basket")
    ]
}


# =====================================
# MEMUAT BASIS ATURAN
# =====================================

@st.cache_data
def load_rules():

    daftar_file = {
        "Eating": "Basis_Aturan_Eating.xlsx",
        "Drinking": "Basis_Aturan_Drinking.xlsx",
        "Brushing Teeth": "Basis_Aturan_Brushing_Teeth.xlsx",
        "Dressing": "Basis_Aturan_Dressing.xlsx",
        "Taking Off Clothes": "Basis_Aturan_Taking_Off_Clothes.xlsx"
    }

    aturan = {}

    for aktivitas, nama_file in daftar_file.items():

        df = pd.read_excel(nama_file, header=1)

        # Membersihkan nama kolom
        df.columns = [
            re.sub(r"\s+", " ", str(kolom)).strip()
            for kolom in df.columns
        ]

        # Menghapus kolom kosong
        df = df.loc[
            :,
            ~df.columns.str.contains("^Unnamed", case=False)
        ]

        df = df.dropna(how="all")

        # Memastikan kolom aturan tersedia
        kolom_wajib = [
            "Kode Aturan",
            "Kondisi (IF)",
            "Kesimpulan (THEN)"
        ]

        kolom_hilang = [
            kolom for kolom in kolom_wajib
            if kolom not in df.columns
        ]

        if kolom_hilang:
            raise ValueError(
                f"File {nama_file} memiliki kolom yang tidak sesuai. "
                f"Kolom terbaca: {list(df.columns)}. "
                f"Kolom yang tidak ditemukan: {kolom_hilang}"
            )

        aturan[aktivitas] = df

    # Penyesuaian aturan Z7 pada Eating
    aturan["Eating"].loc[
        aturan["Eating"]["Kode Aturan"].astype(str).str.strip() == "Z7",
        "Kesimpulan (THEN)"
    ] = "Finished Eating = TRUE"

    return aturan


try:
    basis_aturan = load_rules()

except Exception as e:
    st.error(f"Gagal memuat basis aturan: {e}")
    st.stop()


# =====================================
# MEMBERSIHKAN TEKS
# =====================================

def bersihkan_teks(teks):

    teks = str(teks).strip()
    teks = teks.replace(" = TRUE", "")
    teks = teks.replace("*", "")

    return teks.strip()


# =====================================
# BACKWARD CHAINING
# =====================================

def backward_chaining(tujuan, fakta_awal, basis_aturan):

    def buktikan(goal, fakta, jalur):

        goal = bersihkan_teks(goal)

        if goal in fakta:
            return True, fakta, []

        if goal in jalur:
            return False, fakta, []

        jalur_baru = jalur.copy()
        jalur_baru.add(goal)

        aturan_cocok = basis_aturan[
            basis_aturan["Kesimpulan (THEN)"].apply(bersihkan_teks) == goal
        ]

        for _, aturan in aturan_cocok.iterrows():

            kondisi = [
                bersihkan_teks(item)
                for item in str(aturan["Kondisi (IF)"]).split(" AND ")
            ]

            fakta_cabang = fakta.copy()
            aturan_cabang = []
            semua_terbukti = True

            for item in kondisi:

                berhasil, fakta_baru, aturan_baru = buktikan(
                    item,
                    fakta_cabang,
                    jalur_baru
                )

                if not berhasil:
                    semua_terbukti = False
                    break

                fakta_cabang = fakta_baru
                aturan_cabang.extend(aturan_baru)

            if semua_terbukti:

                fakta_cabang.add(goal)

                kode = str(aturan["Kode Aturan"]).strip()
                aturan_cabang.append(kode)

                return True, fakta_cabang, aturan_cabang

        return False, fakta, []

    berhasil, fakta_hasil, aturan_digunakan = buktikan(
        tujuan,
        set(fakta_awal),
        set()
    )

    aturan_digunakan = list(dict.fromkeys(aturan_digunakan))

    return berhasil, aturan_digunakan


# =====================================
# KLASIFIKASI KEMANDIRIAN
# =====================================

def klasifikasi_kemandirian(physical, gestural, verbal):

    hasil = []

    if physical > 70:
        hasil.append("TO1")

    if gestural >= 70 or (physical <= 70 and verbal <= 70):
        hasil.append("TO2")

    if verbal > 70:
        hasil.append("TO3")

    return hasil


# =====================================
# KETERANGAN KLASIFIKASI
# =====================================

keterangan_klasifikasi = {
    "TO1": "Mandiri",
    "TO2": "Mandiri Sebagian",
    "TO3": "Bergantung pada Bantuan"
}


# =====================================
# INPUT DATA AKTIVITAS
# =====================================

st.header("Input Data Aktivitas")

aktivitas = st.selectbox(
    "Pilih Aktivitas",
    list(data_aktivitas.keys())
)

st.write(
    "Centang tahapan yang dapat dilakukan anak. "
    "Kemudian pilih jenis bantuan pada setiap tahapan."
)

st.divider()


# =====================================
# INPUT JENIS BANTUAN
# =====================================

fakta_input = []
jawaban_prompt = {}

pilihan_bantuan = [
    "Tidak diisi",
    "Physical",
    "Gestural",
    "Verbal"
]

for kode, nama_tahapan in data_aktivitas[aktivitas]:

    st.markdown(f"**{kode} - {nama_tahapan}**")

    pilihan = st.radio(
        "Pilih jenis bantuan:",
        pilihan_bantuan,
        horizontal=True,
        key=f"prompt_{kode}",
        label_visibility="collapsed"
    )

    if pilihan != "Tidak diisi":
        fakta_input.append(kode)
        jawaban_prompt[kode] = pilihan

    st.divider()


# =====================================
# PROSES KLASIFIKASI
# =====================================

if st.button("Proses Klasifikasi", use_container_width=True):

    if len(jawaban_prompt) == 0:

        st.warning("Silakan isi minimal satu tahapan aktivitas.")

    else:

        aturan_aktivitas = basis_aturan[aktivitas]

        berhasil, aturan_digunakan = backward_chaining(
            "Displaying Classification Result",
            fakta_input,
            aturan_aktivitas
        )

        st.header("Hasil Klasifikasi")

        if berhasil:

            st.success(
                "Tujuan berhasil dibuktikan menggunakan Backward Chaining."
            )

            # =====================================
            # MENGHITUNG PERSENTASE BANTUAN
            # =====================================

            total_jawaban = len(jawaban_prompt)

            jumlah_physical = list(jawaban_prompt.values()).count("Physical")
            jumlah_gestural = list(jawaban_prompt.values()).count("Gestural")
            jumlah_verbal = list(jawaban_prompt.values()).count("Verbal")

            persentase_physical = (
                jumlah_physical / total_jawaban
            ) * 100

            persentase_gestural = (
                jumlah_gestural / total_jawaban
            ) * 100

            persentase_verbal = (
                jumlah_verbal / total_jawaban
            ) * 100

            # =====================================
            # KLASIFIKASI KEMANDIRIAN
            # =====================================

            hasil_klasifikasi = klasifikasi_kemandirian(
                persentase_physical,
                persentase_gestural,
                persentase_verbal
            )

            st.subheader("Persentase Jenis Bantuan")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Physical Prompt",
                f"{persentase_physical:.2f}%"
            )

            col2.metric(
                "Gestural Prompt",
                f"{persentase_gestural:.2f}%"
            )

            col3.metric(
                "Verbal Prompt",
                f"{persentase_verbal:.2f}%"
            )

            st.divider()

            # =====================================
            # HASIL KLASIFIKASI
            # =====================================

            st.subheader("Tingkat Kemandirian")

            if hasil_klasifikasi:

                for kode_hasil in hasil_klasifikasi:

                    st.success(
                        f"{kode_hasil} - "
                        f"{keterangan_klasifikasi[kode_hasil]}"
                    )

            else:

                st.warning("Tidak ditemukan klasifikasi.")

            st.divider()

            # =====================================
            # FAKTA AKTIVITAS
            # =====================================

            st.subheader("Fakta Aktivitas")

            st.write(fakta_input)

            # =====================================
            # ATURAN YANG DIGUNAKAN
            # =====================================

            st.subheader("Aturan yang Digunakan")

            if aturan_digunakan:
                st.write(aturan_digunakan)
            else:
                st.write("Tidak ada aturan yang digunakan.")

        else:

            st.error(
                "Tujuan tidak dapat dibuktikan. "
                "Periksa kembali tahapan aktivitas yang diinput."
            )


# =====================================
# FOOTER
# =====================================

st.divider()

st.caption(
    "Sistem Pakar Kemandirian Anak dengan ASD "
    "| Metode Backward Chaining"
)
