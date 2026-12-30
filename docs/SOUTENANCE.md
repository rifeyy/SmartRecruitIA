# SmartRecruitIA • Démonstration DevOps en huit minutes

## Démonstration Azure

Ouvrir [la recette](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/login) puis [la santé de Java](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/api/health). Présenter le profil fictif et les contrôles du fichier laboratoire/azure.txt. Les identifiants restent sur le PC, hors du dépôt. La [fiche Azure](../infra/azure/README.md) décrit la suppression programmée à partir du 1er janvier 2027 à 08 h 14 UTC. Après cette date, utiliser la recette locale et les preuves archivées.

## Recette fonctionnelle sur le PC préparé

Démarrer avec `python devops/recette.py`. Sur ce poste, la commande relance les quatre conteneurs Docker Compose déjà installés et contrôle la santé des services. Utiliser `python devops/recette.py check` pour refaire les contrôles sans redémarrer ou `python devops/recette.py stop` pour arrêter ces quatre conteneurs sans supprimer leurs données. Un seul laboratoire peut utiliser ces ports à la fois.

1. Ouvrir [SmartRecruitIA](http://127.0.0.1:15174/login). Créer un candidat fictif avec une adresse inédite en @smartrecruit.test.
2. Lire le code dans [Mailpit](http://127.0.0.1:18026), valider le compte et ouvrir le tableau de bord. Aucun courriel externe ni service IA réel ne sont configurés.
3. Montrer [la santé de Spring](http://127.0.0.1:15174/api/health). Les mesures JVM, CPU et HTTP sont accessibles sur le réseau Docker interne. Le port 9091 reste sans publication sur Windows.

Le 30 décembre, le test a enregistré un compte fictif, validé son code Mailpit et vérifié la session sur /api/me après redémarrage de PostgreSQL, du web et de Java. Le montage local utilise le JAR de backend/target, les fichiers compilés de frontend/dist et nginx.conf en lecture seule, sur les images locales secure et emsi2. Conserver ces fichiers pour le redémarrage. Cette recette allégée utilise ses propres volumes et exclut la pile Grafana. La conserver séparée du laboratoire Kubernetes.

Sur une autre machine, reconstruire les artefacts avec Maven et npm, puis lancer `node devops/stage.mjs up` depuis la racine avec Docker actif. La commande `node devops/stage.mjs monitor` ajoute Grafana, Prometheus et les sondes au projet Compose standard. Pour les démonstrations Kubernetes, utiliser les commandes du guide EMSI.

## Avant le passage

Ouvrir le [catalogue](https://smart-recruit-ia.vercel.app/login), le [pipeline](https://github.com/rifeyy/SmartRecruitIA/actions), le [rapport](Rapport-DevOps.pdf) et les preuves décompressées. Le dépôt est privé. Partager son écran sans ouvrir de secrets. Les commandes se lancent à la racine. Utiliser uniquement des profils fictifs.

Le poste de préparation a manqué de mémoire et d’espace disque. Garder les preuves hors ligne à portée de main. Sur une machine disposant de ressources suffisantes, suivre les prérequis du [guide](EMSI.md) puis lancer à l’avance `python devops/lab.py up`. Cette commande construit un laboratoire distinct du site Vercel. Ne jamais détruire un cluster pendant la présentation.

## 0 à 2 minutes • La démo publique

Présenter la base de Zakariae SHABI, puis les ajouts DevOps avec assistance de Codex. Signaler au professeur que la réutilisation doit être validée. Rechercher Casablanca, choisir le poste React puis vider la recherche. Vérifier la réponse publique avec `python devops/verify_public.py`. Montrer le brouillon 99 dans [la migration](../infra/demo-offers.sql). La requête de contrôle ne filtre aucune ligne côté client. PostgreSQL exclut le brouillon grâce à la politique de lecture.

## 2 à 4 minutes • Du commit à la recette

Montrer une exécution terminée de GitHub Actions, son SHA, les rapports JaCoCo et Trivy et les deux architectures. Expliquer que la préversion Vercel est indépendante du pipeline Kubernetes. Un échec critique du scan empêche la diffusion des images. La promotion en production reste manuelle. Le guide décrit les prérequis et les contrôles de déploiement.

## 4 à 6 minutes • Vérifier l’isolation

Dans PowerShell sur la machine du laboratoire, contrôler le contexte avant de consulter les composants.

~~~powershell
$env:KUBECONFIG = "$PWD\.smartrecruit\smartrecruit-lab\kubeconfig"
kubectl config current-context
kubectl -n sr-recette get deploy,svc,pvc,ingress,networkpolicy
python devops/verify_mtls.py recette
helm history sr -n sr-recette
~~~

Le contexte attendu est `k3d-smartrecruit-lab`. En cas d’indisponibilité, ouvrir laboratoire/mtls-recette.txt et laboratoire/sr-recette.txt. Expliquer le retour à la révision 1 enregistré en révision 3. Helm restaure la configuration et les images. Une migration SQL incompatible demande une procédure de restauration distincte.

## 6 à 8 minutes • Incident et limites

Dans Grafana, choisir le tableau SmartRecruit et suivre la sonde, le temps de réponse et les erreurs HTTP. Relier l’alerte à la notification Mailpit et aux journaux Loki. Hors ligne, utiliser laboratoire/incident.txt, laboratoire/alertes.txt et la page des mesures du rapport. La durée de détection et le délai de restauration proviennent de deux essais distincts.

## Questions probables

**Pourquoi deux bases ?** La table de démonstration ne contient aucune candidature. PostgreSQL du laboratoire sert les transactions métier. Il n’existe aucune synchronisation entre ces bases.

**Que garantit le mTLS ?** Chaque service contrôle l’identité du pair sur les liaisons configurées. Les appels de boucle locale et les sondes internes ont un périmètre différent. Il faut aussi renouveler les certificats.

**Pourquoi le cloud reste-t-il partiel ?** La recette Azure a une durée limitée et utilise un seul nœud. La production permanente et la reconstruction complète restent à démontrer. Un plan Terraform simulé ne valide ni la création des ressources ni la seconde exécution Ansible.

**Que faudrait-il avant ouverture aux candidats ?** Autorisation de réutilisation, protection des branches côté serveur, cluster géré ou administré, sauvegardes restaurées en test, rotation des certificats, audit des accès et mesure des objectifs de service.
