import streamlit as st
import pandas as pd
import gspread

# Dépendances recommandées à ajouter dans requirements.txt :
# streamlit
# pandas
# gspread

# Initialisation de l'état de session pour le journal des repas
if "meal_rows" not in st.session_state:
    st.session_state.meal_rows = [{"row_id": 0}]
    st.session_state.next_row_id = 1


def get_gsheet_client():
    """Initialise le client Google Sheets à partir des secrets Streamlit."""
    try:
        secrets = st.secrets["connections"]["gsheets"]
    except Exception:
        st.error(
            "La connexion Google Sheets n'est pas configurée. Ajoute [connections.gsheets] dans .streamlit/secrets.toml."
        )
        return None

    required_keys = [
        "type",
        "project_id",
        "private_key_id",
        "private_key",
        "client_email",
        "client_id",
        "auth_uri",
        "token_uri",
        "auth_provider_x509_cert_url",
        "client_x509_cert_url",
    ]
    missing = [key for key in required_keys if not secrets.get(key)]
    if missing:
        st.error(
            f"Clés de configuration Google Sheets manquantes : {', '.join(missing)}"
        )
        return None

    if secrets.get("type") != "service_account":
        st.error("Le type de connexion doit être 'service_account'.")
        return None

    try:
        return gspread.service_account_from_dict(dict(secrets))
    except Exception as exc:
        st.error(f"Impossible d'initialiser le client Google Sheets : {exc}")
        return None


def get_worksheet():
    """Retourne la feuille Google Sheets configurée."""
    client = get_gsheet_client()
    if client is None:
        return None

    try:
        secrets = st.secrets["connections"]["gsheets"]
    except Exception:
        return None

    spreadsheet_url = secrets.get("spreadsheet")
    if not spreadsheet_url:
        st.error("La clé 'spreadsheet' est absente dans les secrets Streamlit.")
        return None

    try:
        sheet = client.open_by_url(spreadsheet_url)
    except Exception as exc:
        st.error(f"Impossible d'ouvrir la feuille Google Sheets : {exc}")
        return None

    worksheet_name = secrets.get("worksheet")
    if worksheet_name:
        try:
            return sheet.worksheet(worksheet_name)
        except Exception as exc:
            st.error(f"Impossible d'ouvrir la feuille '{worksheet_name}' : {exc}")
            return None

    try:
        return sheet.get_worksheet(0)
    except Exception:
        return None


@st.cache_data(ttl=300)
def load_foods() -> pd.DataFrame:
    """Lit la liste des aliments depuis Google Sheets via gspread."""
    worksheet = get_worksheet()
    if worksheet is None:
        return pd.DataFrame(
            columns=["nom", "description", "kcal_pour_100g", "categorie", "sous_categorie"]
        )

    try:
        df = pd.DataFrame(worksheet.get_all_records())
    except Exception as exc:
        st.error(f"Impossible de lire Google Sheets : {exc}")
        return pd.DataFrame(
            columns=["nom", "description", "kcal_pour_100g", "categorie", "sous_categorie"]
        )

    # Normaliser les colonnes attendues
    expected_cols = ["nom", "description", "kcal_pour_100g", "categorie", "sous_categorie"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = ""

    df = df[expected_cols]
    df["kcal_pour_100g"] = pd.to_numeric(df["kcal_pour_100g"], errors="coerce").fillna(0)
    df["nom"] = df["nom"].astype(str).str.strip()
    return df


def save_foods(df: pd.DataFrame) -> None:
    """Met à jour Google Sheets avec les données du DataFrame fourni."""
    worksheet = get_worksheet()
    if worksheet is None:
        return

    try:
        worksheet.clear()
        values = [df.columns.astype(str).tolist()]
        values += [
            ["" if pd.isna(value) else value for value in row]
            for row in df.itertuples(index=False, name=None)
        ]
        worksheet.update(values)
        st.cache_data.clear()
    except Exception as exc:
        st.error(f"Impossible d'écrire dans Google Sheets : {exc}")


def build_category_subcategory_options(df: pd.DataFrame) -> list[tuple[str, str]]:
    combos = []
    for _, row in df.iterrows():
        category = str(row["categorie"]).strip()
        sub_category = str(row["sous_categorie"]).strip()
        combos.append((category, sub_category))
    unique_combos = sorted({combo for combo in combos}, key=lambda item: (item[0].lower(), item[1].lower()))
    return [("", "")] + unique_combos


def format_category_subcategory(option: tuple[str, str]) -> str:
    category, sub_category = option
    if not category and not sub_category:
        return "Toutes catégories / Toutes sous-catégories"
    if category and sub_category:
        return f"{category} / {sub_category}"
    if category:
        return f"{category} / Toutes sous-catégories"
    return f"Sans catégorie / {sub_category}"


def get_filtered_food_names(df: pd.DataFrame, category: str, sub_category: str) -> list[str]:
    filtered = df.copy()
    if category:
        filtered = filtered[filtered["categorie"].astype(str).str.strip() == category]
    if sub_category:
        filtered = filtered[filtered["sous_categorie"].astype(str).str.strip() == sub_category]
    return filtered["nom"].dropna().astype(str).str.strip().tolist()


def add_meal_row() -> None:
    st.session_state.meal_rows.append({"row_id": st.session_state.next_row_id})
    st.session_state.next_row_id += 1


def remove_meal_row(row_id: int) -> None:
    st.session_state.meal_rows = [row for row in st.session_state.meal_rows if row["row_id"] != row_id]


def reset_meal_day() -> None:
    st.session_state.meal_rows = [{"row_id": 0}]
    st.session_state.next_row_id = 1
    for key in list(st.session_state.keys()):
        if key.startswith("food_") or key.startswith("grams_"):
            del st.session_state[key]


def main() -> None:
    st.set_page_config(page_title="Suivi Calories - Google Sheets", layout="wide")
    st.title("Suivi des calories quotidiennes")
    st.write(
        "Utilisez ce tableau pour suivre la consommation de calories de votre fille en enregistrant chaque aliment consommé aujourd'hui."
    )

    foods_df = load_foods()
    food_names = foods_df["nom"].dropna().astype(str).tolist()
    food_placeholder = "Sélectionner un aliment"

    with st.sidebar:
        st.header("Ajouter un nouvel aliment")
        with st.form("new_food_form"):
            name = st.text_input("Nom", max_chars=80)
            description = st.text_area("Description", max_chars=240)
            kcal_100g = st.number_input(
                "Kcal pour 100g", min_value=0.0, step=1.0, format="%.1f"
            )
            category = st.text_input("Catégorie", max_chars=80)
            sub_category = st.text_input("Sous-catégorie", max_chars=80)

            submitted = st.form_submit_button("Ajouter à Google Sheets")
            if submitted:
                if not name.strip():
                    st.warning("Veuillez renseigner le nom de l'aliment.")
                else:
                    new_row = {
                        "nom": name.strip(),
                        "description": description.strip(),
                        "kcal_pour_100g": float(kcal_100g),
                        "categorie": category.strip(),
                        "sous_categorie": sub_category.strip(),
                    }
                    updated_df = pd.concat([foods_df, pd.DataFrame([new_row])], ignore_index=True)
                    save_foods(updated_df)
                    st.success(f"Aliment '{new_row['nom']}' ajouté avec succès.")
                    st.rerun()

    st.subheader("Journal des repas du jour")
    st.markdown(
        "Ajoutez un aliment, indiquez la quantité en grammes, et surveillez le total calorique instantanément."
    )

    category_subcategory_options = build_category_subcategory_options(foods_df)
    category_subcategory_labels = [format_category_subcategory(option) for option in category_subcategory_options]

    if st.button("Ajouter un aliment"):
        add_meal_row()

    total_calories = 0.0
    empty_meal = True

    if not category_subcategory_labels:
        st.warning(
            "Aucune catégorie ou sous-catégorie disponible. Veuillez ajouter des aliments dans la barre latérale."
        )

    for row in st.session_state.meal_rows:
        row_id = row["row_id"]
        food_key = f"food_{row_id}"
        grams_key = f"grams_{row_id}"
        category_subcategory_key = f"category_subcategory_{row_id}"

        if food_key not in st.session_state:
            st.session_state[food_key] = ""
        if grams_key not in st.session_state:
            st.session_state[grams_key] = 100
        if category_subcategory_key not in st.session_state:
            st.session_state[category_subcategory_key] = category_subcategory_labels[0]
        if st.session_state[category_subcategory_key] not in category_subcategory_labels:
            st.session_state[category_subcategory_key] = category_subcategory_labels[0]

        cols = st.columns([3, 3, 2, 1])
        selected_category_subcategory_label = cols[0].selectbox(
            "Catégorie / Sous-catégorie",
            options=category_subcategory_labels,
            index=category_subcategory_labels.index(st.session_state[category_subcategory_key]),
            key=category_subcategory_key,
        )

        selected_index = category_subcategory_labels.index(selected_category_subcategory_label)
        selected_category, selected_subcategory = category_subcategory_options[selected_index]
        filtered_food_names = get_filtered_food_names(
            foods_df,
            selected_category,
            selected_subcategory,
        )

        if st.session_state[food_key] not in filtered_food_names:
            st.session_state[food_key] = ""

        selected_food = cols[1].selectbox(
            "Aliment",
            options=[food_placeholder] + filtered_food_names,
            index=0 if st.session_state[food_key] not in filtered_food_names else filtered_food_names.index(st.session_state[food_key]) + 1,
            key=food_key,
            format_func=lambda x: x if x != food_placeholder else food_placeholder,
        )
        grams = cols[2].number_input(
            "Quantité (g)",
            min_value=0,
            value=int(st.session_state[grams_key]),
            step=10,
            key=grams_key,
        )

        if cols[3].button("Supprimer", key=f"remove_{row_id}"):
            remove_meal_row(row_id)
            st.rerun()

        if selected_food != food_placeholder and selected_food in food_names:
            empty_meal = False
            food_row = foods_df[foods_df["nom"] == selected_food].iloc[0]
            kcal_pour_100g = float(food_row["kcal_pour_100g"])
            meal_calories = (grams * kcal_pour_100g) / 100.0
            total_calories += meal_calories

            cols[0].caption(food_row["description"])
            cols[1].write(f"Kcalories pour 100g : {kcal_pour_100g:.1f}")
            cols[2].write(f"Total : {meal_calories:.1f} kcal")

    st.divider()

    if empty_meal:
        st.info("Aucun repas sélectionné pour l'instant. Ajoutez un aliment et renseignez la quantité.")

    col_metric, col_reset = st.columns([3, 1])
    col_metric.metric("Total calorique du jour", f"{total_calories:.1f} kcal")
    if col_reset.button("Réinitialiser la journée"):
        reset_meal_day()
        st.rerun()

    st.caption(
        "Les aliments sont lus depuis Google Sheets, le journal des repas reste en mémoire de session." 
    )


if __name__ == "__main__":
    main()
