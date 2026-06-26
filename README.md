# calories_convertiseur

Application Streamlit pour suivre les calories ingérées quotidiennement, en utilisant Google Sheets comme base de données d'aliments.

## 🚀 Fonctionnalités

- Lecture de la liste des aliments depuis une feuille Google Sheets
- Ajout de nouveaux aliments directement depuis l'application
- Journal des repas du jour stocké en mémoire de session
- Calcul automatique du total calorique journalier
- Réinitialisation du journal de repas

## 📦 Dépendances

Les dépendances recommandées sont listées dans `requirements.txt` :

- `streamlit`
- `pandas`
- `st-gsheets-connection`

## 🔧 Configuration Google Sheets

1. Crée une feuille de calcul Google Sheets.
2. Ajoute un tableau avec les colonnes suivantes :
   - `nom`
   - `description`
   - `kcal_pour_100g`
   - `categorie`
   - `sous_categorie`
3. Assure-toi que le compte de service ou l'accès utilisé par Streamlit a la permission de lire/écrire cette feuille.
4. Configure la connexion `gsheets` de Streamlit selon ta méthode préférée (par exemple via `secrets.toml` ou variables d'environnement).

> Exemple minimal de `secrets.toml` :
>
> ```toml
> [connections.gsheets]
> type = "gsheets"
> # Ajoute ici les paramètres nécessaires pour ta connexion Google Sheets
> ```

## 🧪 Installation

1. Crée un environnement Python :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Installe les dépendances :

```bash
pip install -r requirements.txt
```

## ▶️ Lancer l’application

Exécute la commande suivante depuis la racine du projet :

```bash
streamlit run app.py
```

Puis ouvre l'URL indiquée dans le terminal.

## 📝 Utilisation

1. Ouvre la barre latérale pour ajouter un nouvel aliment à Google Sheets.
2. Sur la page principale, clique sur `Ajouter un aliment` pour créer une ligne de repas.
3. Sélectionne un aliment et sa quantité en grammes.
4. Le total calorique s’affiche automatiquement.
5. Utilise `Réinitialiser la journée` pour vider le journal en cours.

## 🧩 Remarques

- Les aliments sont sauvegardés dans Google Sheets.
- Le journal des repas du jour est temporaire et reste en mémoire de session.
- Après l'ajout d'un nouvel aliment, la page se recharge pour afficher les données mises à jour.

## 📁 Fichiers principaux

- `app.py` : application Streamlit principale
- `requirements.txt` : liste des dépendances Python
