# Tutoriels

Cette section propose sept laboratoires guidés pour découvrir l'opérateur
KubeDB `v2026.11.15`, MariaDB `12.3.2` et MySQL `9.7.1` dans un bac à sable
local isolé.

Chaque leçon repose sur un espace de noms dédié (`kubedb`, `demo` ou `dev`),
des commandes reproductibles et un nettoyage complet en fin d'exercice.

## Parcours d'apprentissage

| # | Tutoriel | Sujet principal | Environnement cible |
| :--- | :--- | :--- | :--- |
| 0 | [Installer l'opérateur KubeDB en bac à sable](00-installer-operateur-kubedb-bac-a-sable.md) | Licence gratuite, chart `v2026.11.15` (`MySQL` + `MariaDB`) et `kubectl dba` | `kind` ou `minikube` |
| 1 | [Démarrage rapide MariaDB 12.3.2](01-demarrage-rapide-mariadb-autonome.md) | Instance autonome, catalogue de versions et politiques de suppression | `kind` ou `minikube` |
| 2 | [Laboratoire Galera à 3 nœuds](02-deployer-cluster-galera-bac-a-sable.md) | Réplication synchrone multi-primaire et tolérance aux pannes | `kind` ou `minikube` |
| 3 | [Sauvegarde et reprise PITR](03-sauvegarde-et-pitr-bac-a-sable.md) | Sauvegarde logique KubeStash et archivage continu `MariaDBArchiver` | Cluster avec stockage S3/GCS et CSI |
| 4 | [Supervision Prometheus et Grafana](04-superviser-mariadb-prometheus-grafana.md) | `kube-prometheus-stack`, Panopticon et 4 tableaux de bord Grafana | Cluster avec `kubedb-metrics` |
| 5 | [Branchement avec KubeDB Courier](05-creer-branche-mariadb-courier.md) | Clonage copy-on-write inter-espaces de noms sur Ceph RBD | Cluster avec Ceph RBD et Courier |
| 6 | [Démarrage rapide MySQL 9.7.1](06-demarrage-rapide-mysql-autonome.md) | Instance MySQL autonome, `MySQLVersion`, `AppBinding` et `kubectl dba connect` | `kind` ou `minikube` |

## Prérequis communs

- Un cluster Kubernetes de test (`kind` ou `minikube`, `>= 1.26.0`) et
  `kubectl` configuré.
- L'opérateur KubeDB `v2026.11.15` installé via le tutoriel 0 avant les
  tutoriels 1 à 6.
- Un stockage dynamique (`StorageClass`) disponible pour les PVC de test.

**AVERTISSEMENT :** Exécutez ces tutoriels uniquement dans un cluster de bac
à sable isolé. Ne lancez jamais ces commandes sur un environnement de
production.

## Sections associées

| Objectif | Page |
| :--- | :--- |
| Retourner au portail principal | [Accueil](../index.md) |
| Appliquer des procédures d'exploitation | [Guides pratiques](../02-guides-pratiques/index.md) |
| Consulter les spécifications CRD et CLI | [Référence technique](../03-reference/index.md) |
| Comprendre les choix d'architecture | [Explications](../04-explications/index.md) |
