# Azure for Students • Recette du 30 décembre 2026

[Application HTTPS](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/login) · [API Java](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/api/health)

La recette s’appuie sur le code b3573a8. La suppression du groupe sr-emsi-2c7be3b-demo est programmée à partir du **1er janvier 2027 à 08 h 14 UTC**. Le groupe entier et ses données disparaîtront. Ne rien y ajouter de durable. Utiliser uniquement des profils et CV fictifs.

## Architecture

La machine Ubuntu 24.04 Standard_B2as_v2 de Spain Central héberge un nœud K3s. Le groupe de sécurité limite SSH à une adresse IPv4 /32. Le port 80 permet de valider le certificat et le 443 dessert Traefik. L’Ingress HTTPS transmet les requêtes au serveur web par mTLS. Les volumes locaux de PostgreSQL et des CV font 2 Gio chacun. La recette fonctionne indépendamment du catalogue Vercel et Supabase.

La première révision Helm installe les composants applicatifs. La seconde ajoute Prometheus, Alertmanager, Grafana, les sondes, Alloy et Loki. La supervision et Mailpit restent internes. Le courrier de validation est intercepté dans Mailpit.

## Provisionnement en une commande

Depuis la racine du dépôt, pendant la fenêtre autorisée du groupe de démonstration, lancer

```sh
python infra/azure/deploy.py
```

Préparer Terraform 1.12.2, Python 3.11 ou plus récent et les dépendances avec `python -m pip install azure-identity requests`. Utiliser une session Azure locale compatible avec DefaultAzureCredential ou la session Microsoft déjà configurée sur le poste. Définir ARM_SUBSCRIPTION_ID et SR_PUBLIC_KEY (chemin de la clé SSH publique RSA). Sur le poste de recette, le script retrouve aussi ces paramètres dans le dossier local ignoré .smartrecruit. En l’absence de règle SSH, définir SR_ADMIN_CIDR sur une seule IPv4 en /32.

Le groupe étudiant dédié et sa Logic App de suppression doivent déjà être actifs. Le script refuse les autres groupes, une limite désactivée et la dernière heure de la démo. Le mode `python infra/azure/deploy.py plan` initialise aussi le stockage privé si nécessaire, puis affiche les prévisions Terraform et Azure sans appliquer le modèle.

Terraform conserve son état dans un conteneur Blob privé du même groupe. Un seul objet terraform_data déclenche un déploiement ARM incrémental nommé sr-terraform. Le modèle décrit le réseau, le pare-feu, l’IP publique, l’interface et la VM avec son disque. Azure vérifie les écarts avant application. Terraform ne suit pas individuellement ces cinq objets. La suppression du groupe relève de la Logic App. Ne pas utiliser terraform destroy pour arrêter les coûts.

Après application, Azure Run Command installe K3s avec Ansible si le binaire manque, attend un nœud prêt et vérifie les déploiements du namespace sr-recette s’il existe. La recette du 31 décembre a repris la VM existante. Azure a confirmé le déploiement et la seconde application a produit zéro ajout, modification ou suppression. La création sur une machine vierge reste à tester. Sur une VM vierge, installer ensuite l’application avec Helm selon la section suivante.

Le budget de 10 USD concerne toute la démo. Avec le tarif estimé de 0,0978 USD/h, 36 heures de calcul représentent environ 3,52 USD, hors disque, IP, stockage, trafic et automatisation. La limite de l’abonnement porte sur tout le crédit étudiant. Elle ne coupe pas la démo à 10 USD. Contrôler les coûts du groupe dans Azure et sa disparition après l’échéance.

## Installation sur une nouvelle VM dédiée

Le script suppose une VM x86_64 déjà provisionnée avec un DNS public Azure et les ports requis. Il utilise Certbot et accepte les conditions de Let's Encrypt pour l’émission du certificat. Consulter ces conditions avant toute nouvelle exécution. Le provisionnement Azure et le nettoyage sont des étapes distinctes.

Copier devops, infra/ansible, infra/azure, les deux Dockerfiles et .dockerignore, backend/target/backend-0.0.1-SNAPSHOT.jar, frontend/dist et frontend/nginx.conf. Exclure les clés, les fichiers .env et .smartrecruit. Sur le serveur, définir DNS et SHA puis lancer depuis la racine du projet.

~~~bash
sudo bash infra/azure/recette.sh "$DNS" "$SHA"
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml helm upgrade sr devops -n sr-recette --reuse-values --set monitoring=true --atomic --timeout 8m
sudo k3s kubectl -n sr-recette get deploy,pvc,ingress
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml python3 devops/verify_mtls.py recette
curl -fsS "https://$DNS/api/health"
~~~

## Preuves et fin de vie

Les dix déploiements sont prêts. La deuxième exécution Ansible donne huit tâches réussies sans changement ni échec. Les contrôles du 30 décembre figurent dans laboratoire/azure.txt de l’archive des preuves.

La Logic App expire-demo vérifie l’heure toutes les trente minutes. Son identité managée dispose du rôle Contributor limité au groupe de démonstration. Elle lit le groupe avant l’échéance puis demande sa suppression à partir de cette heure. Le premier contrôle a réussi. Vérifier la disparition du groupe et le solde après cette échéance. Le coût réel dépend de l’usage et de la suppression effective.
