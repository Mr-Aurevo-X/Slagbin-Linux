# Audit — Slagbin-Linux

Dépôt autonome tiré de `apps/slagbin` du monorepo `linux-flatpak-suite` (branche
`verif/linux-audit`, 2026-12-13) avec son historique (`git subtree split`). Le code partagé
(`infra/suite_common`) et le kit Uni-UI (`ui_kit/`) sont copiés dans le dépôt.

## Changements à la séparation

- `suite_common/` copié depuis `infra/suite_common` ; le manifest ne référence plus `../../infra`.
- Vérification des mises à jour (opt-in, désactivée par défaut) : cible `Mr-Aurevo-X/Slagbin-Linux` (au lieu de
  `linux-flatpak-releases`). Tant que le dépôt est privé ou sans release, le bouton affiche
  « Aucune release publiée pour le moment » ; la vérification au démarrage reste silencieuse.
- Tests de `suite_common` (mises à jour, VDF Steam) copiés dans `tests/`.
- Fichiers légaux GPL-3.0-or-later (LICENSE, LICENSE.fr.md, NOTICE, PRIVACY, SECURITY, TERMS,
  THIRD_PARTY_NOTICES, TRADEMARK) adaptés à l'app ; README en anglais.
- `packaging/build-flatpak.sh` produit `dist/io.github.mraurevox.slagbin.flatpak` ;
  `packaging/RELEASE_NOTES.md` : notes de la release en anglais.
- App-id inchangé (`io.github.mraurevox.slagbin`), chemins de configuration inchangés
  (`~/.var/app/…/config/Mr-Aurevo-X/linux-flatpak-suite/slagbin/`) : les données existantes restent.
- Publié le 2026-12-13 avec l'accord de l'utilisateur : dépôt public `Mr-Aurevo-X/Slagbin-Linux`, release `v1.2.0` (bundle Flatpak GNOME 51 uniquement). Aucun autre réglage GitHub modifié.

## Audit de la suite — Slagbin — nettoyage caches gaming

**Vérifié en lançant** : Scanner liste les caches de la bibliothèque factice ; « Supprimer » → dialogue de confirmation ; Annuler ne supprime rien ; Supprimer efface le cache, et la save du prefix (`pfx/drive_c/users/…`) reste intacte. 12 tests pytest.

**Corrigé**
- **Aucune validation** : `delete_cache` faisait `rmtree` sur n'importe quel chemin. Seuls `steamapps/shadercache/<id>` et `compatdata/<id>/shadercache` (orphelins : `compatdata/<id>`) d'une bibliothèque Steam connue sont acceptés, chemin résolu, sans lien symbolique.
- La liste des caches contenait `compatdata/<id>/pfx/drive/c/users`, le dossier **des saves** du prefix Wine. Inoffensif jusqu'ici seulement à cause de la faute de frappe (`drive/c` au lieu de `drive_c`) → retiré.
- Orphelins : les prefixes des **jeux non-Steam** (AppID ≥ 2³¹ : Heroic, Lutris, émulateurs…) et le prefix `0` étaient proposés à la suppression → exclus ; avertissement si une bibliothèque configurée n'est pas montée.
- Aucune confirmation avant suppression → dialogue explicite (taille, chemin, saves locales pour les orphelins).

**Reste** : dans le Flatpak, les dossiers Steam sont montés `:ro` → la suppression échoue (Le manifest monte `xdg-data/Steam:ro` et `/run/media:ro` : vérifié dans le sandbox, ces dossiers sont en lecture seule. Passer ces montages en écriture élargit le sandbox ; non modifié, décision produit à prendre).
