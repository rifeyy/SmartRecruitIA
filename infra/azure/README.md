# Azure for Students • Recette du 30 décembre 2026

[Application HTTPS](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/login) · [API Java](https://smartrecruitia-2c7be3b.spaincentral.cloudapp.azure.com/api/health)

La recette s’appuie sur le code b3573a8. La suppression du groupe sr-emsi-2c7be3b-demo est programmée à partir du **1er janvier 2027 à 08 h 14 UTC**. Le groupe entier et ses données disparaîtront. Ne rien y ajouter de durable. Utiliser uniquement des profils et CV fictifs.

## Architecture

La machine Ubuntu 24.04 Standard_B2as_v2 de Spain Central héberge un nœud K3s. Le groupe de sécurité limite SSH à une adresse IPv4 /32. Le port 80 permet de valider le certificat et le 443 dessert Traefik. L’Ingress HTTPS transmet les requêtes au serveur web par mTLS. Les volumes locaux de PostgreSQL et des CV font 2 Gio chacun. La recette fonctionne indépendamment du catalogue Vercel et Supabase.

La première révision Helm installe les composants applicatifs. La seconde ajoute Prometheus, Alertmanager, Grafana, les sondes, Alloy et Loki. La supervision et Mailpit restent internes. Le courrier de validation est intercepté dans Mailpit.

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
