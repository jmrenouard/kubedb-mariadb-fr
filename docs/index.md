# Documentation KubeDB MariaDB (v2026.11.15)

KubeDB automatise le déploiement et l'exploitation de MariaDB sur
Kubernetes. Cette documentation couvre la version `v2026.11.15`, incluant
MariaDB `12.3.2`, MaxScale sur `11.8.5` LTS et le branchement Courier.

## Nouveautés de la version v2026.11.15

- **Catalogue MariaDB 12.3.2 :** 15 versions prises en charge jusqu'à
  `12.3.2` (`ghcr.io/appscode-images/mariadb:12.3.2-noble`).
- **MaxScale sur 11.8.5 LTS :** les clusters `MariaDBReplication`
  utilisent MariaDB `11.8.5` LTS pour la stabilité du basculement.
- **Branchement KubeDB Courier :** clones instantanés sur Ceph RBD avec
  rafraîchissement planifié, rotation root et post-actions PII.
- **Autoscaling stockage intégré :** le serveur
  `kubedb-autoscaler.storage-metrics-server` expose
  `custom.metrics.k8s.io` sans Prometheus externe.
- **Reconfiguration maîtrisée :** `spec.configuration.restart` accepte
  `auto`, `"false"` ou `"true"` sur les requêtes `Reconfigure`.
- **Observabilité Grafana complète :** intégration de
  `kube-prometheus-stack`, Panopticon `v2026.4.30`, Grafana Operator
  `v2026.6.12` et quatre tableaux de bord MariaDB.

## Fonctionnalités MariaDB prises en charge

| Fonctionnalité | Statut | Portée technique v2026.11.15 |
| :--- | :---: | :--- |
| Clustering et haute disponibilité | ✓ | Galera `12.3.2`, MaxScale `11.8.5` LTS, Galera distribué OCM |
| Volumes persistants durables | ✓ | `Durable` (PVC via `StorageClass`) et `Ephemeral` (`emptyDir`) |
| Sauvegarde instantanée et planifiée | ✓ | KubeStash (`BackupConfiguration`) et Stash logique |
| Archivage continu et reprise PITR | ✓ | `MariaDBArchiver` (binlogs + snapshots CSI) vers S3 ou NFS |
| Branchement de base de données | ✓ | `courier.kubedb.com/v1alpha1` `Branch` (local et multi-cluster) |
| Initialisation par scripts et Git | ✓ | `spec.init` avec scripts `.sql`, `.sql.gz`, `.sh` et `git-sync` |
| Configuration et images personnalisées | ✓ | `my.cnf`, `PodTemplate`, registre privé et `MariaDBVersion` |
| Opérations Day-2 déclaratives | ✓ | `MariaDBOpsRequest`, autoscaling calcul/stockage et GitOps |
| Chiffrement TLS et rotation d'accès | ✓ | `cert-manager`, `requireSSL`, `ReconfigureTLS` et `RotateAuth` |
| Supervision Prometheus et Grafana | ✓ | Prometheus intégré, Prometheus Operator, Panopticon et 4 tableaux |

## Cycle de vie d'un objet MariaDB

L'opérateur KubeDB surveille les ressources `MariaDB` et réconcilie les
objets Kubernetes associés en continu.

![Cycle de vie MariaDB KubeDB](assets/architecture/mariadb-lifecycle.png)

## Carte de l'écosystème KubeDB MariaDB

```mermaid
flowchart TB
    CRD["Ressource MariaDB (kubedb.com/v1)"]
    Galera["Cluster Galera (MariaDB 12.3.2)"]
    MaxScale["Réplication MaxScale (MariaDB 11.8.5 LTS)"]
    Dist["Galera distribué (OCM et KubeSlice)"]
    Ops["Opérations Day-2 (MariaDBOpsRequest)"]
    Auto["Autoscaler et storage-metrics-server"]
    Prot["Protection (KubeStash et MariaDBArchiver PITR)"]
    Obs["Observabilité (Prometheus, Panopticon et Grafana)"]
    Branch["Branchement Courier (Branch sur Ceph RBD)"]

    CRD --> Galera
    CRD --> MaxScale
    CRD --> Dist
    Ops --> CRD
    Auto --> Ops
    Prot --> CRD
    CRD --> Obs
    CRD --> Branch
```

![Carte de l'écosystème KubeDB MariaDB diagram 1](assets/diagrams/index-d1.png)

## Explorer la documentation

Chaque section répond à un besoin précis, de la prise en main guidée
jusqu'aux décisions d'architecture.

| Section | Objectif | Point d'entrée |
| :--- | :--- | :--- |
| **Tutoriels** | Apprendre par la pratique sur bac à sable local | [Tutoriels](01-tutoriels/index.md) |
| **Guides pratiques** | Exécuter des procédures d'exploitation et runbooks | [Guides pratiques](02-guides-pratiques/index.md) |
| **Référence** | Consulter les CRD, paramètres, ports, CLI et statuts | [Référence](03-reference/index.md) |
| **Explications** | Comprendre l'architecture, les compromis et les ADR | [Explications](04-explications/index.md) |
