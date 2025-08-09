# app.py

import streamlit as st
import pandas as pd
import joblib
import os

# --- KONFIGURASI HALAMAN STREAMLIT ---
st.set_page_config(
    page_title="Prediksi Profitabilitas Menu",
    page_icon="📈",
    layout="centered",
)


# --- FUNGSI UNTUK MEMUAT FILE CSS ---
def load_css(file_name):
    """Membaca file CSS dan menyuntikkannya ke dalam aplikasi Streamlit."""
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# --- MEMANGGIL FUNGSI CSS DI AWAL APLIKASI ---
# Pastikan file 'styles.css' berada di folder yang sama dengan 'app.py'
load_css("templates/styles.css")


# --- FUNGSI UNTUK MEMUAT MODEL DAN DATA (DENGAN CACHING) ---
@st.cache_resource
def load_assets():
    """Memuat model, encoder, dan data mapping dari file."""
    print("Memuat aset untuk pertama kali...")
    try:
        model_path = os.path.join("model", "best_model.joblib")
        label_encoder_path = os.path.join("model", "label_encoder.joblib")
        data_path = os.path.join("data", "restaurant_profit.csv")
        model = joblib.load(model_path)
        label_encoder = joblib.load(label_encoder_path)
        df = pd.read_csv(data_path, delimiter=";")

        restaurant_menu_mapping = {}
        for restaurant_id in sorted(df["RestaurantID"].unique()):
            restaurant_df = df[df["RestaurantID"] == restaurant_id]
            category_mapping = (
                restaurant_df.groupby("MenuCategory")["MenuItem"]
                .apply(lambda x: sorted(list(set(x))))
                .to_dict()
            )
            restaurant_menu_mapping[restaurant_id] = category_mapping

        menu_ingredients_mapping = (
            df.drop_duplicates(subset="MenuItem")
            .set_index("MenuItem")["Ingredients"]
            .to_dict()
        )
        print("Aset berhasil dimuat.")
        return model, label_encoder, restaurant_menu_mapping, menu_ingredients_mapping
    except FileNotFoundError as e:
        st.error(f"Error: File tidak ditemukan - {e}. Pastikan path file sudah benar.")
        return None, None, None, None


# --- MEMUAT ASET ---
model, label_encoder, restaurant_menu_mapping, menu_ingredients_mapping = load_assets()

# --- TAMPILAN ANTARMUKA (UI) ---
st.title("Analisis & Prediksi Profitabilitas 📈")
st.markdown(
    "Isi detail menu di bawah untuk mendapatkan prediksi profitabilitas beserta analisis dan rekomendasi strategisnya."
)

if model is None:
    st.stop()

# --- INPUT WIDGETS ---
col1, col2 = st.columns(2)
with col1:
    restaurant_list = [""] + list(restaurant_menu_mapping.keys())
    selected_restaurant = st.selectbox(
        "Pilih Restoran",
        options=restaurant_list,
        format_func=lambda x: "Pilih Opsi..." if x == "" else x,
    )

category_list = [""]
if selected_restaurant:
    category_list.extend(list(restaurant_menu_mapping[selected_restaurant].keys()))

with col2:
    selected_category = st.selectbox(
        "Pilih Kategori",
        options=category_list,
        format_func=lambda x: "Pilih Opsi..." if x == "" else x,
        disabled=not selected_restaurant,
    )

menu_item_list = [""]
if selected_restaurant and selected_category:
    menu_item_list.extend(
        restaurant_menu_mapping[selected_restaurant][selected_category]
    )

selected_item = st.selectbox(
    "Pilih Nama Item",
    options=menu_item_list,
    format_func=lambda x: "Pilih Opsi..." if x == "" else x,
    disabled=not selected_category,
)

ingredients_value = ""
if selected_item:
    ingredients_value = (
        menu_ingredients_mapping.get(selected_item, "")
        .replace("[", "")
        .replace("]", "")
        .replace("'", "")
    )

col3, col4 = st.columns(2)
with col3:
    ingredients_input = st.text_input(
        "Bahan-bahan (terisi otomatis)",
        value=ingredients_value,
    )
with col4:
    price_input = st.number_input(
        "Harga ($)",
        min_value=0.01,
        step=0.50,
        format="%.2f",
    )

st.divider()

# Tombol submit yang akan menggunakan gaya dari styles.css
submit_button = st.button("🚀 Analisis & Prediksi", use_container_width=True)

# --- LOGIKA PREDIKSI ---
if submit_button:
    if not all([selected_restaurant, selected_category, selected_item, price_input]):
        st.warning("Mohon lengkapi semua field sebelum melakukan prediksi.")
    else:
        with st.spinner("Sedang menganalisis..."):
            try:
                input_data = {
                    "RestaurantID": selected_restaurant,
                    "MenuCategory": selected_category,
                    "MenuItem": selected_item,
                    "Ingredients": ingredients_input,
                    "Price": float(price_input),
                }
                input_df = pd.DataFrame([input_data])

                prediction_encoded = model.predict(input_df)
                prediction = label_encoder.inverse_transform(prediction_encoded)[0]
                prediction_text = f"Prediksi Profitabilitas: {prediction}"

                if prediction == "High":
                    prediction_color = "text-green-500"
                    analysis_text = "Menu ini memiliki potensi profitabilitas yang sangat baik. Biaya bahan baku dan harga jual sudah optimal."
                    recommendation_text = "Prioritaskan item ini. Tonjolkan dalam promosi atau sebagai 'Chef's Recommendation' untuk meningkatkan volume penjualan."
                elif prediction == "Medium":
                    prediction_color = "text-yellow-500"
                    analysis_text = "Profitabilitas menu ini berada di tingkat standar. Merupakan tulang punggung menu yang stabil."
                    recommendation_text = "Tinjau biaya bahan baku secara berkala untuk mencari peluang efisiensi. Pertimbangkan kenaikan harga minor jika pasar memungkinkan."
                else:  # Low
                    prediction_color = "text-red-500"
                    analysis_text = "Perhatian! Menu ini memiliki profitabilitas rendah dan berisiko mengurangi keuntungan restoran secara keseluruhan."
                    recommendation_text = "Lakukan rekayasa menu (menu engineering): coba ganti bahan yang lebih murah, sesuaikan harga jual secara signifikan, atau pertimbangkan untuk menghapus item ini dari menu."

                with open("templates/index.html", "r", encoding="utf-8") as f:
                    html_content = f.read()

                try:
                    result_html_template = html_content.split(
                        '<div id="result-container"'
                    )[1].split("{% endif %}")[0]
                    result_html_template = (
                        '<div id="result-container"' + result_html_template
                    )
                except IndexError:
                    st.error(
                        "Tidak dapat menemukan 'result-container' di dalam templates/index.html. Pastikan ID tersebut ada."
                    )
                    st.stop()

                final_html = result_html_template.replace(
                    "{{ prediction_color }}", prediction_color
                )
                final_html = final_html.replace(
                    "{{ prediction_text }}", prediction_text
                )
                final_html = final_html.replace("{{ analysis_text }}", analysis_text)
                final_html = final_html.replace(
                    "{{ recommendation_text }}", recommendation_text
                )

                st.subheader("Hasil Analisis")
                st.html(final_html)

            except Exception as e:
                st.error(f"Terjadi error saat melakukan prediksi: {e}")
