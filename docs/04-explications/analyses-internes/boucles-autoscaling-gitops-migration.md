# Boucles d'autoscaling, recommandations, GitOps et mécanique de migration

Au-delà des opérations manuelles `MariaDBOpsRequest`, KubeDB automatise le
dimensionnement, la maintenance préventive, le déploiement GitOps et la
migration continue grâce à quatre boucles de contrôle spécialisées.

## Vue d'ensemble des boucles de contrôle

Chaque contrôleur d'automatisation délègue les mutations de base à
`MariaDBOpsRequest` (ou exécute un Job Courier dédié pour la migration).
Cette architecture centralise les garde-fous de disponibilité.

```mermaid
flowchart TB
    subgraph Auto["Autoscaling (MariaDBAutoscaler)"]
        VPA["VPA-Recommender modifie (CPU et memoire)"]
        SMS["storage-metrics-server (custom.metrics.k8s.io)"]
    end

    subgraph Rec["Maintenance preventive"]
        OMRec["Ops-Manager (detection version, TLS, auth)"]
        Sup["KubeDB Supervisor + ApprovalPolicy et MaintenanceWindow"]
        OMRec --> Sup
    end

    subgraph Git["Deploiement declaratif"]
        Repo["Depot Git + ArgoCD ou FluxCD"]
        GitOp["KubeDB GitOps Operator (gitops.kubedb.com/v1alpha1)"]
        Repo --> GitOp
    end

    subgraph Mig["Migration Courier"]
        MigCR["MariaDBMigration (courier.kubedb.com/v1alpha1)"]
        MigJob["Job Schema -> Snapshot parallele -> CDC Streaming"]
        MigCR --> MigJob
    end

    OpsReq["MariaDBOpsRequest (ops.kubedb.com/v1alpha1)"]
    DB["Cluster MariaDB (kubedb.com/v1)"]

    VPA -->|"VerticalScaling"| OpsReq
    SMS -->|"VolumeExpansion"| OpsReq
    Sup -->|"Update, TLS, RotateAuth"| OpsReq
    GitOp -->|"Provisionnement"| DB
    GitOp -->|"Mutations Day-2"| OpsReq
    OpsReq --> DB
    MigJob -->|"Injection donnees"| DB
```

![Vue d'ensemble des boucles de contrôle diagram 1](../../assets/diagrams/04-explications-analyses-internes-boucles-autoscaling-gitops-migration-d1.png)

## Autoscaling calcul et stockage

La ressource `MariaDBAutoscaler` (`autoscaling.kubedb.com/v1alpha1`) anime
deux boucles distinctes pour le calcul et le stockage.

### Boucle d'autoscaling calcul (VPA)

L'opérateur KubeDB Autoscaler embarque une version adaptée du composant
Kubernetes `VPA-Recommender`. Il observe la consommation CPU et mémoire des
composants MariaDB et publie ses recommandations dans `status`.

![Autoscaling calcul](../../assets/architecture/mdas-compute.png)

Lorsque les recommandations divergent des ressources configurées,
l'autoscaler crée un `MariaDBOpsRequest` de type `VerticalScaling`. En
déploiement distribué OCM, le contrôleur interroge le champ
`monitoring.prometheus.url` défini par spoke dans la `PlacementPolicy`.

### Boucle d'autoscaling stockage

Pour le stockage, l'autoscaler surveille le taux d'occupation des volumes
persistants via le serveur intégré `storage-metrics-server`
(`custom.metrics.k8s.io`), activé par
`--set kubedb-autoscaler.storage-metrics-server.enabled=true`.

![Autoscaling stockage](../../assets/architecture/mdas-storage.jpeg)

Dès que l'occupation dépasse `usageThreshold`, l'autoscaler génère un
`MariaDBOpsRequest` `VolumeExpansion` augmentant la capacité de
`scalingThreshold` pour cent selon `expansionMode` (`Online` ou `Offline`).

En topologie distribuée, chaque entrée de `PlacementPolicy` fixe la
`storageClassName` extensible du spoke ainsi que son endpoint Prometheus
lorsque la télémétrie multi-cluster est agrégée depuis les spokes.

## Moteur de recommandations et approbation

L'Ops-Manager surveille l'état courant des bases MariaDB et crée des objets
`Recommendation` dès qu'une maintenance préventive devient nécessaire. Aucune
action ne s'exécute avant approbation explicite ou automatique.

![Recommandations](../../assets/architecture/recommendation-generation.png)

L'approbation passe soit par une validation manuelle
(`status.approvalStatus: Approved`), soit par une `ApprovalPolicy` associée
à une `MaintenanceWindow`. Le **KubeDB Supervisor** crée alors le
`MariaDBOpsRequest` correspondant et suit son exécution.

| Type de recommandation | Déclencheur sur l'objet `MariaDB` | Seuil de génération |
| :--- | :--- | :--- |
| **Version Update** | Nouvelle version majeure, mineure ou corrective dans le catalogue | Dès publication dans `MariaDBVersion` |
| **Same-Version Update** | Nouvelle image conteneur (correctif sécurité) pour la même version | Dès mise à jour de l'image cible |
| **TLS Certificate Rotation** | Expiration proche des certificats `spec.tls.certificates[].duration` | Moins d'un mois restant (ou un tiers si durée inférieure à 1 mois) |
| **Authentication Secret Rotation** | Échéance proche de `spec.authSecret.rotateAfter` | Moins d'un mois restant (ou un tiers si durée inférieure à 1 mois) |

## Réconciliation GitOps déclarative

Les outils GitOps (ArgoCD ou FluxCD) ne manipulent pas directement des
requêtes impératives ponctuelles. L'opérateur KubeDB GitOps résout ce
décalage via l'API `gitops.kubedb.com/v1alpha1`.

![Flux GitOps KubeDB](../../assets/architecture/gitops.jpg)

Le manifeste `MariaDB` sous `gitops.kubedb.com/v1alpha1` est stocké dans
Git et synchronisé sur le cluster. Lors du déploiement initial, l'opérateur
GitOps génère l'objet `kubedb.com/v1` `MariaDB` correspondant.

Lorsqu'un changement Git modifie la version, les réplicas, le stockage,
TLS ou les accès, l'opérateur GitOps réagit. Il génère le
`MariaDBOpsRequest` adapté pour appliquer l'évolution sans rupture.

## Mécanique interne de Courier MariaDBMigration

La ressource `MariaDBMigration` (`courier.kubedb.com/v1alpha1`) migre une
base MariaDB externe ou gérée vers une instance KubeDB cible. L'opérateur
`kubedb-courier` lance un Job configuré par `jobDefaults` et `jobTemplate`.

Les connexions source et cible (`connectionInfo`) s'appuient en priorité
sur un objet `AppBinding` (ou sur une chaîne `url` avec certificats TLS
`caFile`, `certFile`, `keyFile` et `serverName`). Le champ `maxConnections`
borne la pression exercée sur chaque instance.

Le Job de migration enchaîne trois phases configurables :

1. **Schéma (`spec.source.schema`) :** recrée les bases et tables sur la
   cible en excluant automatiquement les bases système (`mysql`,
   `information_schema`, `performance_schema`, `sys`).
2. **Cliché initial parallèle (`spec.source.snapshot`) :** transfère les
   lignes existantes via un pipeline réglable (`workers` par défaut à `3`,
   `sinkers` à `3`, `buffer` à `10`, `read_batch_size` à `5000` et
   `write_batch_size` à `500`).
3. **Flux CDC (`spec.source.streaming`) :** réplique en continu les
   modifications survenues depuis le cliché initial jusqu'à la bascule
   applicative.

Le statut expose `status.phase` (`Pending`, `Running`, `Succeeded`,
`Failed`), ainsi que `Stage`, `Lag` et `Progress` dans `status.progress`
pour piloter la fenêtre de bascule.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Autoscaling calcul | [Configurer l'autoscaling calcul et recommandations](../../02-guides-pratiques/exploitation/configurer-autoscaling-calcul.md) |
| Autoscaling stockage | [Configurer l'autoscaling stockage intégré](../../02-guides-pratiques/exploitation/configurer-autoscaling-stockage.md) |
| Déploiement GitOps | [Gérer les déploiements MariaDB avec GitOps](../../02-guides-pratiques/deploiement/deployer-avec-gitops.md) |
| Migration de base | [Migrer une base MariaDB avec MariaDBMigration](../../02-guides-pratiques/deploiement/migrer-base-mariadb.md) |
| Spécifications CRD | [Référence OpsRequest, Autoscaler et Migration](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md) |
| Arbitrage stockage | [ADR-003 : Métriques de stockage intégrées](../decisions-architecture/adr-003-serveur-metriques-stockage-integre.md) |
