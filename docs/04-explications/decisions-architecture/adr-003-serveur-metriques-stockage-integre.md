# ADR-003 : serveur intégré de métriques de stockage pour l'autoscaling MariaDB

| Attribut | Valeur |
| :--- | :--- |
| **Statut** | Accepté |
| **Date** | `2026-11-15` |
| **Décideurs** | Ingénierie Plateforme, Exploitation SRE |
| **Version cible** | KubeDB MariaDB `v2026.11.15` |

## Contexte

Jusqu'à KubeDB `v2026.7.10`, l'autoscaling des volumes persistants MariaDB
exigeait le déploiement préalable de `Metrics Server` et d'une pile
Prometheus externe (`kube-prometheus-stack`), y compris sur chaque spoke en
architecture distribuée.

Cette dépendance créait un couplage opérationnel fort entre l'observabilité
et la disponibilité du stockage. Une panne ou une dérive de configuration
Prometheus empêchait l'extension automatique des PVC et exposait les bases
à une saturation disque.

Dans KubeDB `v2026.11.15`, le chart KubeDB intègre un serveur dédié activé
par l'option `--set kubedb-autoscaler.storage-metrics-server.enabled=true`.
Ce composant sert l'API `custom.metrics.k8s.io` directement pour
l'autoscaler de stockage.

## Vue d'architecture

```mermaid
flowchart TD
    PVC["Volumes persistants MariaDB (StorageClass extensible)"]
    SMS["kubedb-autoscaler storage-metrics-server"]
    API["API custom.metrics.k8s.io"]
    AS["KubeDB Autoscaler (MariaDBAutoscaler)"]
    Ops["MariaDBOpsRequest (type: VolumeExpansion)"]
    Mgr["KubeDB Ops-Manager"]

    PVC -->|"Collecte occupation volume"| SMS
    SMS -->|"Expose metriques PVC"| API
    API -->|"Seuil usageThreshold depasse"| AS
    AS -->|"Genere requete (+ scalingThreshold)"| Ops
    Ops --> Mgr
    Mgr -->|"Extension Online ou Offline"| PVC
```

![Vue d'architecture diagram 1](../../assets/diagrams/04-explications-decisions-architecture-adr-003-serveur-metriques-stockage-integre-d1.png)

## Options envisagées et compromis

| Option | Dépendances requises | Fiabilité d'extension PVC | Empreinte opérationnelle | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Option A : Serveur intégré `storage-metrics-server`** | Option Helm `kubedb-autoscaler.storage-metrics-server.enabled=true` | Élevée (indépendant de Prometheus externe) | Faible (géré avec le chart KubeDB) | **Retenue** |
| **Option B : Prometheus externe + Metrics Server** | `kube-prometheus-stack`, `ServiceMonitor` et `Metrics Server` | Moyenne (sensible aux dérives de scraping) | Élevée (cycle de vie séparé sur chaque cluster) | Rejetée comme prérequis stockage |
| **Option C : Extension manuelle uniquement** | Supervision humaine + `MariaDBOpsRequest` manuel | Faible face aux pics rapides d'écriture | Moyenne (astreinte réactive) | Rejetée pour la production |

## Décision

Activer systématiquement le serveur intégré de métriques de stockage lors
de l'installation Helm de KubeDB :
`--set kubedb-autoscaler.storage-metrics-server.enabled=true`.

Découpler entièrement l'autoscaling de stockage de la pile Prometheus
applicative pour les clusters mono-cluster. Conserver `kube-prometheus-stack`
uniquement pour les tableaux de bord Grafana, l'alerte SRE et la
télémétrie de calcul distribuée.

Imposer une `StorageClass` avec `ALLOWVOLUMEEXPANSION=true` (par exemple
TopoLVM ou Longhorn) dans tous les profils `MariaDBAutoscaler` et dans
chaque entrée `distributionRules[].storageClassName` d'une
`PlacementPolicy` distribuée.

## Conséquences

### Positives

- Supprime la dépendance obligatoire envers `Metrics Server` et Prometheus
  externe pour prévenir la saturation disque des clusters MariaDB.
- Expose directement l'occupation des PVC sur `custom.metrics.k8s.io` avec
  une configuration uniforme entre environnements.
- L'autoscaler génère automatiquement un `MariaDBOpsRequest`
  `VolumeExpansion` (mode `Online` ou `Offline`) dès que `usageThreshold`
  est franchi, en ajoutant `scalingThreshold` pour cent à la taille.

### Négatives et risques d'exploitation

- Le composant `storage-metrics-server` ajoute un serveur d'API agrégé dans
  le cluster qui exige une surveillance de disponibilité au même titre que
  l'opérateur KubeDB.
- En déploiement distribué OCM (`petset.features.ocm.enabled=true`), les
  règles `PlacementPolicy` conservent le champ `monitoring.prometheus.url`
  par spoke lorsque l'autoscaling multi-cluster collecte la télémétrie
  calcul et stockage sur les spokes.
- Une `StorageClass` dont `ALLOWVOLUMEEXPANSION` vaut `false` (comme
  `local-path`) provoque l'échec de toute extension déclenchée.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Activation stockage | [Configurer l'autoscaling stockage intégré](../../02-guides-pratiques/exploitation/configurer-autoscaling-stockage.md) |
| Paramètres `MariaDBAutoscaler` | [Référence OpsRequest, Autoscaler et Migration](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md) |
| Options Helm complètes | [Référence CLI et options Helm](../../03-reference/cli-et-scripts/reference-kubectl-helm-maxctrl.md) |
| Boucles de contrôle | [Autoscaling, recommandations, GitOps et migration](../analyses-internes/boucles-autoscaling-gitops-migration.md) |
