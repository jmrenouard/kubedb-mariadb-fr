# Tutoriels

Cette section propose cinq laboratoires guidés pour découvrir KubeDB MariaDB
v2026.11.15 dans un bac à sable local isolé.

Chaque leçon repose sur un espace de noms dédié (`demo` ou `dev`), des
commandes reproductibles et un nettoyage complet en fin d'exercice.

## Parcours d'apprentissage

| # | Tutoriel | Sujet principal | Environnement cible |
| :--- | :--- | :--- | :--- |
| 1 | [Démarrage rapide MariaDB 12.3.2](01-demarrage-rapide-mariadb-autonome.md) | Instance autonome, catalogue de versions et politiques de suppression | `kind` ou `minikube` |
| 2 | [Laboratoire Galera à 3 nœuds](02-deployer-cluster-galera-bac-a-sable.md) | Réplication synchrone multi-primaire et tolérance aux pannes | `kind` ou `minikube` |
| 3 | [Sauvegarde et reprise PITR](03-sauvegarde-et-pitr-bac-a-sable.md) | Sauvegarde logique KubeStash et archivage continu `MariaDBArchiver` | Cluster avec stockage S3/GCS et CSI |
| 4 | [Supervision Prometheus et Grafana](04-superviser-mariadb-prometheus-grafana.md) | `kube-prometheus-stack`, Panopticon et 4 tableaux de bord Grafana | Cluster avec `kubedb-metrics` |
| 5 | [Branchement avec KubeDB Courier](05-creer-branche-mariadb-courier.md) | Clonage copy-on-write inter-espaces de noms sur Ceph RBD | Cluster avec Ceph RBD et Courier |

## Prérequis communs

- Un cluster Kubernetes de test (`kind` ou `minikube`) et `kubectl` configuré.
- L'opérateur KubeDB v2026.11.15 installé dans le cluster de laboratoire.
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
