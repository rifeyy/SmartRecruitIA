# Contribuer à SmartRecruitIA

SmartRecruitIA permet de suivre une candidature et de comparer les compétences mentionnées dans un CV avec celles d’une offre. Le score mesure la couverture du texte. La décision de recrutement reste humaine.

## Faire un premier essai

Suivez le [guide de démarrage](README.md#démarrage) et utilisez uniquement des données fictives. Deux essais sont possibles sans modifier le code.

- [Installation Windows #7](https://github.com/rifeyy/SmartRecruitIA/issues/7) — indiquez à quelle étape vous avez pu ouvrir l’application ou ce qui vous a bloqué.
- [Comparaison PDF et DOCX #8](https://github.com/rifeyy/SmartRecruitIA/issues/8) — vérifiez si le format du fichier change les compétences relevées pour le même texte.

## Partager un retour

Cherchez un sujet similaire dans les [issues](https://github.com/rifeyy/SmartRecruitIA/issues). Ajoutez un commentaire au sujet existant ou ouvrez une issue en français ou en anglais. Un essai réussi est aussi utile si vous précisez le contexte.

```text
Objectif de l’essai ou de la réutilisation
Révision testée (git rev-parse --short HEAD)
Système et versions des outils
Étapes suivies avec des données fictives
Résultat attendu et résultat observé
Étape à clarifier ou amélioration proposée
```

Ne publiez jamais de CV réel, de coordonnées, de secrets ou de journaux bruts. Pour une faille de sécurité, suivez la [procédure de signalement privé](SECURITY.md).

## Proposer une modification

1. Créez un fork et une branche à partir de `main`. Gardez un seul objectif par pull request.
2. Pour une correction, décrivez comment reproduire le problème et ajoutez si possible un test qui échoue avant le correctif.
3. Lancez les vérifications adaptées depuis le dossier concerné. Les commandes ci-dessous utilisent PowerShell.

| Dossier | Vérifications |
| --- | --- |
| `frontend` | `npm.cmd ci`, `npm.cmd run lint`, `npm.cmd run test:startup` et `npm.cmd run build` |
| `backend` | Avec Docker actif, exécutez `.\mvnw.cmd -B -ntp verify` |
| Documentation | Vérifiez les liens et les commandes modifiés dans l’aperçu GitHub. |

Consultez la [procédure de validation](README.md#validation) pour les parcours complets. Dans la pull request vers `main`, liez l’issue, expliquez l’effet du changement et indiquez les tests exécutés ou manquants.

Le projet est distribué sous [licence MIT](LICENSE).
