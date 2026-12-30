# SmartRecruit IA · Dossier DevOps EMSI

Le dépôt personnel [rifeyy/SmartRecruitIA](https://github.com/rifeyy/SmartRecruitIA) dérive du [projet de Zakariae SHABI](https://github.com/zakariaeshabi/SmartRecruitIA). L’historique conserve ses commits. La base comprenait Spring Boot, React, Docker Compose, les tests et une première chaîne GitHub Actions. Le travail d’intégration présenté ici ajoute notamment la couverture, l’analyse statique, le déploiement Kubernetes, le modèle AWS et les contrôles de supervision avec assistance de Codex. Vérifier avec l’encadrant la recevabilité de la base et les règles de travail individuel avant remise.

## Contrôle des livrables EMSI

[Rapport PDF des essais](Rapport-DevOps.pdf) · [Livraison de référence](https://github.com/rifeyy/SmartRecruitIA/actions/runs/52155177811)

| Critère, page 23 | Éléments vérifiables | Limite |
|---|---|---|
| Dépôt Git | README, historique, branches main et devops/ci-cd | Protection de main indisponible sur ce forfait privé |
| Pipeline CI/CD | Tests, JaCoCo, Semgrep, Gitleaks, Trivy, images GHCR et recette K3s | Ancienne dépendance jjwt-impl retirée, vérifier le dernier rapport Trivy |
| Infrastructure | Laboratoire automatisé, module Terraform et playbook Ansible | AWS simulé, exécution réelle non validée |
| Application | [Recette Azure HTTPS](../infra/azure/README.md), restauration chronométrée en local | Production simulée, recette temporaire |
| Observabilité | Prometheus, Grafana, Loki, quatre règles testées par promtool, notifications Mailpit | Pas de mesure de disponibilité sur un mois |
| Documentation | Architecture, guide, rapport PDF et scénario de soutenance | Valider la réutilisation de la base applicative avec le professeur |

## Architecture et choix

~~~mermaid
flowchart TD
  PR[Push ou PR] --> C[Java 17 et JaCoCo]
  PR --> D[React et TypeScript]
  PR --> S[Gitleaks, Semgrep, Terraform, Ansible et Helm]
  C --> T[Docker Compose et Playwright]
  D --> T
  S --> T
  T --> V[Trivy et inventaires CycloneDX]
  V --> K[Recette éphémère K3s]
  K -->|push main validé| R[Images privées GHCR par SHA]
  R -->|validation humaine| P[Production K3s]
  A[Terraform AWS] --> B[Ansible]
  B --> P
  P --> M[Prometheus et Grafana]
  M --> N[Alertmanager et SMTP]
  P --> L[Alloy et Loki]
  L --> M
~~~

La branche de développement est `devops/ci-cd`. Valider les changements sur cette branche puis avancer `main` sur une révision approuvée. Sur ce dépôt privé l’API GitHub a refusé la protection des branches (403). Le script `.githooks/pre-push` bloque localement les mises à jour et suppressions de main. Sur un nouveau clone, vérifier les hooks existants avant de le copier en mode exécutable dans `.git/hooks/pre-push`. Utiliser une branche puis une pull request. Les autres clones et l’interface GitHub ne sont pas couverts par ce contrôle.

Les jobs de validation peuvent lire le dépôt. Seul le job de publication obtient `packages:write`. Les demandes de fusion ne publient rien. Consulter les artefacts de [GitHub Actions](https://github.com/rifeyy/SmartRecruitIA/actions) pour le rapport JaCoCo, le JAR, le site et les inventaires Trivy. Le contrôle Semgrep applique quatre règles ciblées aux sources Java et TypeScript. Oxlint, le compilateur et les tests complètent ces contrôles. Toute faille critique signalée sur les images bloque la livraison.

## Démonstration sur le PC préparé

Démarrer Docker Desktop. Dans le terminal IntelliJ à la racine, exécuter `python devops/demo.py`. Le script vérifie le contexte K3d local, réactive le cluster du TP si nécessaire et ouvre les redirections sur la boucle locale. Entrée ferme les redirections. Le cluster sr-emsi du TP conserve ses volumes. Pour le suspendre sur ce poste, utiliser `.\.smartrecruit\tools\k3d.exe cluster stop sr-emsi`. Les exécutables, certificats de test et accès Kubernetes ne font pas partie du dépôt.

### Vérifier une démonstration déjà lancée

Depuis un second terminal, lancer `python devops/verify_demo.py`. Le test lit la page de connexion, la santé de l’API, les deux services Mailpit, le tableau Grafana, les sondes Web et API et la collecte Spring. Il renvoie un code non nul en cas d’échec et ne consulte pas le contenu des messages.

Pour exécuter le serveur de redirection sans saisie interactive, utiliser `python devops/demo.py --serve`. Lancer `python devops/demo.py --stop` dans un second terminal pour fermer ces redirections. Le cluster et ses volumes sont conservés. Ne pas lancer deux instances sur les mêmes ports.

## Recréer le laboratoire local

Prévoir Docker Linux, Git, OpenSSL 3, Python 3.10+, JDK 17, Node 24, kubectl, k3d 5.8.3 et Helm 3.18.6 dans le PATH. Laisser libres le port 16551 et les ports de consultation. À la racine du dépôt, le premier démarrage télécharge les images et compile les deux services.

~~~powershell
python devops/lab.py up
$env:KUBECONFIG = "$PWD\.smartrecruit\smartrecruit-lab\kubeconfig"
kubectl get pods,ingress,hpa -n sr-recette
kubectl -n sr-recette port-forward svc/web 15174:8080
~~~

Ouvrir http://127.0.0.1:15174/login. Pour les autres commandes, ouvrir un deuxième terminal et y définir le même KUBECONFIG. Chaque redirection reste active jusqu’à Ctrl+C. Pour voir le code de vérification d’un compte fictif, utiliser la redirection Mailpit du même namespace.

~~~powershell
kubectl -n sr-recette port-forward svc/mail 18026:8025
kubectl -n sr-dev port-forward svc/grafana 13000:3000
kubectl -n sr-dev port-forward svc/metrics 19090:9090
kubectl -n sr-dev port-forward svc/loki 13100:3100
python devops/notify-test.py
~~~

Le script crée les espaces dev et recette avec courrier factice. Le profil prod est séparé pour éviter toute promotion involontaire. Le mode `ci` réutilise les deux images contrôlées du runner et teste la route Web → API → PostgreSQL. Les secrets générés restent dans Kubernetes et les PVC conservent les données au cours des mises à jour. `python devops/lab.py down --confirm-delete` détruit le cluster smartrecruit-lab et toutes ses données. Pour repartir de zéro, relancer `python devops/lab.py up`.

## Chiffrement interne et sessions

Le chart Kubernetes requiert K3s avec prise en charge des sidecars natifs et les CRD Traefik. `devops/bootstrap.py` appelle `devops/mtls.py` pour créer une autorité distincte par namespace, puis une identité par service et une identité Traefik. Seuls les certificats, les clés propres aux services et le certificat public de l’autorité sont chargés dans les Secrets Kubernetes. La clé de signature temporaire de l’autorité est supprimée après émission. Avant l’expiration des certificats à un an, préparer un nouvel environnement avec de nouvelles identités et migrer les volumes avec sauvegarde. Le renouvellement automatique n’est pas configuré.

Les services communiquent avec leur proxy local sur la boucle locale du pod. Nginx vérifie le certificat serveur, son nom et le certificat client sur chaque liaison entre pods. Les politiques d’entrée limitent les ports par rôle. Le chemin couvre Traefik, Web, API, PostgreSQL, le SMTP de test, les sondes, les métriques, Alertmanager, Grafana et Loki. Alloy accède également à l’API Kubernetes par HTTPS. Les ports locaux de démonstration, les sondes kubelet et la pile Docker Compose indépendante ne font pas partie du mTLS entre pods.

Sur le poste de démonstration, définir `$env:KUBECONFIG = "$PWD\.smartrecruit\sr-emsi.kubeconfig"`. Exécuter `python devops/verify_mtls.py recette` ou remplacer recette par dev ou prod. Le contrôle vérifie la santé à travers les services puis présente une demande sans certificat client en vérifiant l’identité TLS du serveur. Aucun secret privé ne figure dans le rapport.

Le backend remplace JJWT par java-jwt. Il exige une session signée avec sujet, identifiant utilisateur, version, date d’émission et expiration. Les tests de session vérifient notamment la signature, les formats autorisés et la configuration de clé. Les résultats antérieurs au changement restent historiques.

## Recette, production et retour arrière

Le chart impose un namespace par environnement, un Ingress Traefik, des sondes, des volumes dédiés et des politiques d’entrée. Les pods applicatifs ne reçoivent pas de jeton Kubernetes. Le compte observer lit les pods et déploiements sans accès aux secrets. Le collecteur possède seulement les droits de lecture des pods et de leurs journaux dans son namespace. Le port 9091 reste interne. Seule la couche Web est élastique, entre une et cinq répliques, au seuil de 70 % CPU. La production démarre avec deux répliques Web. L’API conserve une réplique et un volume local pour les CV.

Le script Bash `devops/release.sh` cible un cluster déjà configuré. Renseigner KUBECONFIG, SITE_HOST, TLS_CERT, TLS_KEY et REGISTRY_CONFIG. Ce dernier désigne un fichier Docker avec un droit de lecture GHCR limité aux paquets, sans gestionnaire d’identifiants externe. Utiliser une révision de 40 caractères dont la livraison a réussi. Pour la production, fournir aussi SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER, SMTP_PASSWORD et ALERT_EMAIL. Configurer un serveur STARTTLS. Les secrets applicatifs sont créés une fois, leur rotation est une opération distincte.

~~~bash
bash devops/release.sh recette "$REVISION"
# Après contrôle du domaine, de la recette et de la compatibilité Flyway,
# charger la configuration de production et confirmer le SHA choisi.
APPROVE_SHA="$REVISION" bash devops/release.sh prod "$REVISION"
helm history sr -n sr-prod
python3 devops/rollback.py prod "$PREVIOUS_REVISION"
~~~

Le retour arrière restaure les déploiements Helm puis vérifie les deux rollouts et la santé applicative. Vérifier les migrations et sauvegarder PostgreSQL et les CV avant chaque changement incompatible. Le retour Helm ne restaure aucune donnée. Ne pas réutiliser les anciennes images touchées par l’alerte Tomcat.

## AWS, uniquement sur demande

Ce parcours est payant et n’a pas été exécuté. Il nécessite Bash Linux, Terraform 1.12, AWS CLI, OpenSSH, Ansible, Helm, kubectl et Python. Le modèle crée un VPC, un sous-réseau, une route, un groupe de sécurité, une clé publique et une VM Ubuntu t3.xlarge avec 50 Gio de stockage chiffré. SSH est réservé à une IPv4 /32. Seul HTTPS est ouvert au public. K3s chiffre ses secrets sur disque. Les flux applicatifs entre pods utilisent le mTLS du chart. Une production réelle requiert aussi un dispositif de sauvegarde, une gestion du DNS, le renouvellement des certificats et une revue des accès.

Validation hors ligne après téléchargement du fournisseur, sans identifiants AWS ni création de ressources :

~~~bash
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
terraform -chdir=infra test
ansible-playbook -i localhost, --syntax-check infra/ansible/site.yml
~~~

Pour un futur déploiement, prévoir un bucket S3 privé versionné dans AWS_REGION, avec accès à l’état et au fichier de verrouillage. Définir STATE_BUCKET, AWS_REGION, SSH_KEY (chemin de clé privée dédiée), TF_VAR_admin_cidr, REVISION et les paramètres de release. Faire approuver le coût au préalable. `bash infra/aws.sh plan` montre les ressources. `CONFIRM_COST=sr-emsi bash infra/aws.sh up` provisionne, vérifie l’empreinte SSH via la console EC2, configure K3s par Ansible et déploie la recette via un tunnel temporaire. Configurer le DNS vers la sortie host. Pour une nouvelle cible, ajuster les variables SITE_HOST et TLS. La destruction est volontairement distincte et irréversible avec `CONFIRM_DESTROY=sr-emsi-delete-data bash infra/aws.sh destroy`. Le bucket externe reste sous le contrôle de son propriétaire.

## Démonstration et limites

1. Montrer les jobs, le rapport de couverture et les inventaires de la révision. Expliquer le blocage de Tomcat 11.0.27 lors de la [recette initiale](https://github.com/rifeyy/SmartRecruitIA/actions/runs/51652560264), puis le passage à 11.0.30.
2. Afficher les pods et le HPA. Appeler /api/health et vérifier le statut UP. Présenter les namespaces et la séparation des données.
3. Dans Grafana, ouvrir le tableau smartrecruit. Observer CPU, mémoire JVM, taux 5xx et p95. Dans Loki, interroger `{service="web"}`. Le filtre Alloy conserve des événements techniques limités et évite les CV, adresses et jetons.
4. Fermer les redirections du script de démonstration, puis exécuter `python devops/notify-test.py` dans le laboratoire. Les règles sont testées séparément par promtool. Montrer les notifications synthétiques dans Mailpit du namespace sr-dev.
5. Après une deuxième version saine, sélectionner une révision compatible dans `helm history sr -n sr-recette`. Mesurer le retour avec `python devops/rollback.py recette N`, en remplaçant N par la révision.

Une interruption contrôlée de la sonde dans sr-dev a produit une notification dans Mailpit en 90,4 s. La sonde a ensuite été remise en service. Les essais locaux sur K3s ont montré un rollback en 19,1 s, trois simulations de règles avec retour à la normale et trois notifications reçues par Mailpit. Les profils recette et production ont été essayés avec TLS local et données synthétiques. Le laboratoire est mono-nœud. Les journaux et séries de supervision sont temporaires. Les objectifs de 99,5 % de disponibilité, de réponse sous 300 ms et de détection en moins de cinq minutes nécessitent des mesures sur une période représentative.

**Mesure sur recette locale.** Sur 50 appels séquentiels à /api/health, sur la même connexion TLS 1.3 via Traefik et kubectl port-forward, 50 réponses valides, médiane 7,1 ms, p95 10,3 ms et maximum 13,9 ms. Cet échantillon sur une route légère ne mesure pas la disponibilité mensuelle. La [recette automatisée validée](https://github.com/rifeyy/SmartRecruitIA/actions/runs/51653427288) couvre les tests Java, React, les parcours Chrome, les analyses et le déploiement K3s.
