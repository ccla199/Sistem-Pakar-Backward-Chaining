import streamlit as st
import pandas as pd

# =====================================
# KONFIGURASI HALAMAN
# =====================================

st.set_page_config(
    page_title="Sistem Pakar Backward Chaining",
    page_icon="🧩",
    layout="wide"
)


# =====================================
# MEMUAT CSS
# =====================================

def load_css():
    try:
        with open("style.css") as f:
            st.markdown(
                f"<style>{f.read()}</style>",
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
# DATA TAHAPAN AKTIVITAS
# =====================================

daftar_tahapan = {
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

    aturan = {
        "Eating": pd.read_excel(
            "Basis_Aturan_Eating.xlsx", header=1
        ),

        "Drinking": pd.read_excel(
            "Basis_Aturan_Drinking.xlsx", header=1
        ),

        "Brushing Teeth": pd.read_excel(
            "Basis_Aturan_Brushing_Teeth.xlsx", header=1
        ),

        "Dressing": pd.read_excel(
            "Basis_Aturan_Dressing.xlsx", header=1
        ),

        "Taking Off Clothes": pd.read_excel(
            "Basis_Aturan_Taking_Off_Clothes.xlsx", header=1
        )
    }

    for nama in aturan:

        aturan[nama] = aturan[nama].loc[
            :,
            ~aturan[nama].columns.astype(str).str.startswith("Unnamed")
        ]

        aturan[nama] = aturan[nama].dropna(
            axis=1, how="all"
        )

    # Penyesuaian aturan Z7 sesuai notebook
    aturan["Eating"].loc[
        aturan["Eating"]["Kode Aturan"] == "Z7",
        "Kesimpulan (THEN)"
    ] = "Finished Eating = TRUE"

    return aturan


# =====================================
# FUNGSI BACKWARD CHAINING
# =====================================

def bersihkan_teks(teks):

    return (
        str(teks)
        .replace(" = TRUE", "")
        .replace("*", "")
        .strip()
    )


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
            basis_aturan["Kesimpulan (THEN)"].apply(
                bersihkan_teks
            ) == goal
        ]

        for _, aturan in aturan_cocok.iterrows():

            kondisi = [
                bersihkan_teks(item)
                for item in str(
                    aturan["Kondisi (IF)"]
                ).split(" AND ")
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

                kode = str(
                    aturan["Kode Aturan"]
                ).strip()

                aturan_cabang.append(kode)

                return True, fakta_cabang, aturan_cabang

        return False, fakta, []

    berhasil, fakta_hasil, aturan_digunakan = buktikan(
        tujuan,
        set(fakta_awal),
        set()
    )

    aturan_digunakan = list(
        dict.fromkeys(aturan_digunakan)
    )

    return berhasil, aturan_digunakan


# =====================================
# FUNGSI PERSENTASE BANTUAN
# =====================================

def hitung_persentase_prompt(jawaban):

    total = len(jawaban)

    if total == 0:
        return 0, 0, 0

    physical = jawaban.count("Physical") / total * 100
    gestural = jawaban.count("Gestural") / total * 100
    verbal = jawaban.count("Verbal") / total * 100

    return physical, gestural, verbal


# =====================================
# FUNGSI KLASIFIKASI
# =====================================

def klasifikasi_kemandirian(physical, gestural, verbal):

    hasil = []

    if physical > 70:
        hasil.append("TO1")

    if gestural >= 70 or (
        physical <= 70 and verbal <= 70
    ):
        hasil.append("TO2")

    if verbal > 70:
        hasil.append("TO3")

    return hasil


nama_klasifikasi = {
    "TO1": "Mandiri",
    "TO2": "Mandiri Sebagian",
    "TO3": "Bergantung pada Bantuan"
}


# =====================================
# MEMUAT DATA ATURAN
# =====================================

try:
    basis_aturan = load_rules()

except Exception as e:
    st.error(
        "Gagal memuat file Excel basis aturan. "
        "Pastikan semua file Excel sudah diunggah."
    )
    st.code(str(e))
    st.stop()


# =====================================
# INPUT AKTIVITAS
# =====================================

st.header("Kuesioner Aktivitas")

nama_aktivitas = st.selectbox(
    "Pilih aktivitas:",
    list(daftar_tahapan.keys())
)

st.write(
    "Pilih jenis bantuan yang dibutuhkan "
    "pada setiap tahapan."
)

fakta_input = []
jawaban_prompt = []

pilihan_bantuan = [
    "Tidak diisi",
    "Physical",
    "Gestural",
    "Verbal"
]

for nomor, (kode, nama) in enumerate(
    daftar_tahapan[nama_aktivitas], start=1
):

    st.markdown(f"**{nomor}. {nama}**")

    bantuan = st.radio(
        "Jenis bantuan:",
        pilihan_bantuan,
        index=0,
        key=f"bantuan_{kode}",
        horizontal=False
    )

    if bantuan != "Tidak diisi":
        fakta_input.append(kode)
        jawaban_prompt.append(bantuan)

    st.divider()


# =====================================
# PROSES BACKWARD CHAINING
# =====================================

if st.button(
    "Proses Klasifikasi",
    type="primary",
    use_container_width=True
):

    if not jawaban_prompt:

        st.warning(
            "Silakan isi minimal satu jenis bantuan "
            "pada tahapan aktivitas."
        )

    else:

        tujuan = "Displaying Classification Result"

        berhasil, aturan_digunakan = backward_chaining(
            tujuan,
            fakta_input,
            basis_aturan[nama_aktivitas]
        )

        physical, gestural, verbal = (
            hitung_persentase_prompt(jawaban_prompt)
        )

        st.header("Hasil Klasifikasi")

        if berhasil:

            hasil = klasifikasi_kemandirian(
                physical,
                gestural,
                verbal
            )

            st.success(
                "Tujuan berhasil dibuktikan "
                "menggunakan Backward Chaining."
            )

            st.subheader("Tingkat Kemandirian")

            if hasil:

                for kode in hasil:
                    st.info(
                        f"{kode} - {nama_klasifikasi[kode]}"
                    )

            else:

                st.warning(
                    "Tidak ditemukan kategori klasifikasi."
                )

        else:

            st.error(
                "Tujuan tidak berhasil dibuktikan. "
                "Tahapan aktivitas belum memenuhi aturan."
            )

        # =====================================
        # PERSENTASE BANTUAN
        # =====================================

        st.subheader("Persentase Jenis Bantuan")

        col1, col2, col3 = st.columns(3)

        col1.metric("Physical", f"{physical:.2f}%")
        col2.metric("Gestural", f"{gestural:.2f}%")
        col3.metric("Verbal", f"{verbal:.2f}%")

        # =====================================
        # FAKTA YANG DIMASUKKAN
        # =====================================

        st.subheader("Fakta yang Dimasukkan")

        st.write(fakta_input)

        # =====================================
        # ATURAN YANG DIGUNAKAN
        # =====================================

        st.subheader("Aturan yang Digunakan")

        if aturan_digunakan:

            st.write(", ".join(aturan_digunakan))

            st.write(
                f"Jumlah aturan digunakan: "
                f"{len(aturan_digunakan)}"
            )

        else:

            st.write("Tidak ada aturan yang digunakan.")

        # =====================================
        # RINGKASAN PENGUJIAN
        # =====================================

        st.subheader("Ringkasan Pengujian")

        ringkasan = pd.DataFrame({
            "Keterangan": [
                "Aktivitas",
                "Status Pembuktian",
                "Jumlah Tahapan Terisi",
                "Jumlah Aturan Digunakan",
                "Persentase Physical",
                "Persentase Gestural",
                "Persentase Verbal"
            ],

            "Hasil": [
                nama_aktivitas,
                "Berhasil" if berhasil else "Gagal",
                len(fakta_input),
                len(aturan_digunakan),
                f"{physical:.2f}%",
                f"{gestural:.2f}%",
                f"{verbal:.2f}%"
            ]
        })

        st.dataframe(
            ringkasan,
            use_container_width=True,
            hide_index=True
        )


# =====================================
# FOOTER
# =====================================

st.divider()

st.caption(
    "Sistem Pakar Kemandirian Anak dengan ASD "
    "| Metode Backward Chaining"
)
