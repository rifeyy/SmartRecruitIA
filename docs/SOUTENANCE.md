# SmartRecruitIA • Démonstration DevOps en huit minutes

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

**Pourquoi le cloud reste-t-il partiel ?** Le périmètre retenu limite l’hébergement à Vercel et Supabase. Il manque une cible de calcul persistante pour Spring et K3s. Un plan Terraform simulé ne valide ni la création des ressources ni la seconde exécution Ansible.

**Que faudrait-il avant ouverture aux candidats ?** Autorisation de réutilisation, protection des branches côté serveur, cluster géré ou administré, sauvegardes restaurées en test, rotation des certificats, audit des accès et mesure des objectifs de service.
