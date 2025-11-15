#!/usr/bin/env python3
import re
from pathlib import Path

src_path = Path("BACKTESTER_v3_2_43.py")
dst_path = Path("BACKTESTER_v3_2_43.fixed.py")

if not src_path.exists():
    raise SystemExit("Fichier BACKTESTER_v3_2_43.py introuvable dans le dossier courant.")

text = src_path.read_text(encoding='utf-8')

# -- 1) Remplacer les accès iloc aux odds en convertissant 1-based -> 0-based
# Cherche patterns du type: odds_series = pd.to_numeric(group_df.iloc[:, odds_ref], errors='coerce')
# et remplace par le bloc sécurisé qui convertit odds_ref -> odds_idx = int(odds_ref) - 1
pattern_iloc = re.compile(
    r"if isinstance\(\s*odds_ref\s*,\s*str\s*\):\s*\n\s*if\s+odds_ref\s+not\s+in\s+group_df\.columns:\s*\n\s*return\s+None\s*\n\s*odds_series\s*=\s*pd\.to_numeric\(group_df\[odds_ref\],\s*errors='coerce'\)\s*\n\s*else:\s*\n\s*odds_series\s*=\s*pd\.to_numeric\(group_df\.iloc\[:,\s*odds_ref\],\s*errors='coerce'\)",
    flags=re.MULTILINE
)

replacement_iloc = (
    "if isinstance(odds_ref, str):\n"
    "        if odds_ref not in group_df.columns:\n"
    "            return None\n"
    "        odds_series = pd.to_numeric(group_df[odds_ref], errors='coerce')\n"
    "    else:\n"
    "        # odds_ref in the CSV mapping are 1-based line numbers -> convert to 0-based iloc index\n"
    "        try:\n"
    "            odds_idx = int(odds_ref) - 1\n"
    "        except Exception:\n"
    "            odds_idx = odds_ref\n"
    "        odds_series = pd.to_numeric(group_df.iloc[:, odds_idx], errors='coerce')"
)

text_new = pattern_iloc.sub(replacement_iloc, text)

# -- 2) Ajouter processed_rows counting: replace pattern where total_stakes += stake occurs inside loop
# We'll replace in the three metric functions by adding processed_rows and using it in return.

# helper to inject processed_rows increment after 'total_stakes += stake' within metric functions
text_new = re.sub(
    r"(for idx, row in group_df\.iterrows\(\):\s*\n\s*odd_value = odds_series\.loc\[idx\]\s*\n\s*if pd\.isna\(odd_value\) or odd_value <= 1\.01:\s*\n\s*continue\s*\n\s*total_stakes \+= stake\s*)",
    r"\1\n        processed_rows += 1\n",
    text_new,
    flags=re.MULTILINE
)

# -- 3) Ensure processed_rows variable is declared in the function scopes:
text_new = re.sub(
    r"(wins = 0\s*\n\s*losses = 0\s*\n\s*profit = 0\.0\s*\n\s*total_stakes = 0\s*\n)",
    r"\1    processed_rows = 0  # nombre réel de paris traités (non ignorés)\n",
    text_new,
    flags=re.MULTILINE
)

# -- 4) Replace return {'Matchs': len(group_df), ...} with 'Matchs': processed_rows
text_new = re.sub(
    r"'Matchs'\s*:\s*len\(group_df\)",
    "'Matchs': processed_rows",
    text_new
)

# Write the patched file
dst_path.write_text(text_new, encoding='utf-8')
print(f"Patch appliqué -> {dst_path} créé. Vérifie les modifications manuellement si nécessaire.")

# Pause pour voir le résultat avant fermeture
input("\nAppuyez sur Entrée pour fermer...")
