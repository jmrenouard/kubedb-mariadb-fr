# Architecture de sauvegarde, reprise PITR et branchement de base de données

KubeDB MariaDB `v2026.11.15` articule quatre mécanismes complémentaires
pour la protection et le clonage des données : KubeStash, Stash,
`MariaDBArchiver` (PITR) et KubeDB Courier `Branch`.

## Architecture KubeStash (sauvegarde nouvelle génération)

KubeStash est la solution de sauvegarde cloud-native d'AppsCode incluse
dans la licence KubeDB. Elle s'appuie sur `restic` pour chiffrer et
dédupliquer les sauvegardes vers S3, GCS, Azure Blob, MinIO ou NFS.

![KubeDB et KubeStash](../../assets/architecture/kubedb-plus-kubestash.svg)

L'architecture KubeStash découple le stockage cible (`BackupStorage`) des
politiques de sauvegarde (`BackupConfiguration`) et de rétention
(`RetentionPolicy`). L'opérateur initialise un fichier `metadata.yaml` sur
le backend puis un `Repository` dédié par session.

![Flux KubeStash](../../assets/architecture/kubestash-backup-overview.svg)

À chaque exécution instantanée ou planifiée par `CronJob`, KubeStash crée
une `BackupSession`, résout l'`Addon` et la `Function` MariaDB, puis lance
un Job de sauvegarde. Ce Job lit la connexion dans l'`AppBinding`.

Le flux de sortie du dump logique est transmis directement en continu vers
le backend distant. Le pod de sauvegarde ne requiert donc aucun volume
temporaire de la taille complète de la base.

![Restauration](../../assets/architecture/kubestash-restore-overview.svg)

Lors d'une `RestoreSession`, KubeStash réhydrate un `Snapshot` en flux
continu vers la base cible via son `AppBinding`. L'état de chaque composant
est enregistré dans le statut de la session.

## Architecture Stash (sauvegarde logique historique)

Stash reste pris en charge dans la licence KubeDB pour les environnements
existants utilisant les tâches `mariadb-backup-12.3.2` et
`mariadb-restore-12.3.2` basées sur `mysqldump` et `restic`.

![KubeDB et Stash](../../assets/architecture/kubedb-plus-stash.svg)

Dans Stash, l'utilisateur crée directement un `Repository` et une
`BackupConfiguration` ciblant l'`AppBinding` MariaDB. Un `CronJob` crée les
`BackupSession` périodiques qui déclenchent les Jobs de dump en streaming.

![Sauvegarde Stash](../../assets/architecture/stash-logical-backup.svg)

À la fin de chaque Job, Stash transmet des métriques Prometheus à sa
Pushgateway intégrée et met à jour le statut du `Repository`. La
restauration suit le même flux en pipeline vers la base cible.

![Restauration Stash](../../assets/architecture/stash-logical-restore.svg)

## Archivage continu et reprise à un instant donné (PITR)

Les sauvegardes planifiées laissent une fenêtre de perte entre deux clichés.
La ressource `MariaDBArchiver` (`archiver.kubedb.com/v1alpha1`) élimine cet
écart en combinant clichés complets CSI et archivage continu des binlogs.

Le conteneur MariaDB démarre avec `--log-bin`, `--log-slave-updates` et
`--wsrep-gtid-mode=ON`. Un pod `mariadb-sidekick` surveille chaque rotation
de journal binaire et téléverse immédiatement le fichier vers le backend.

```mermaid
flowchart LR
    DB["Cluster MariaDB (log-bin et wsrep-gtid-mode)"]
    Side["Pod mariadb-sidekick (export binlogs)"]
    Arch["MariaDBArchiver (archiver.kubedb.com/v1alpha1)"]
    Snap["VolumeSnapshotter (cliche complet CSI)"]
    Man["Sauvegarde manifestes"]
    Store["BackupStorage S3 ou NFS (chiffre RESTIC_PASSWORD)"]
    Ret["RetentionPolicy (maxRetentionPeriod et last)"]
    Rest["Nouveau MariaDB (spec.init.archiver)"]

    DB -->|"Rotation binlog"| Side
    Side -->|"Flux continu"| Store
    Arch --> Snap
    Arch --> Man
    Arch -.-> Ret
    Snap --> Store
    Man --> Store
    Store -->|"Base complete + rejeu jusqu'a recoveryTimestamp"| Rest
```

![Archivage continu et reprise à un instant donné (PITR) diagram 1](../../assets/diagrams/04-explications-vue-architecture-architecture-sauvegarde-pitr-branching-d1.png)

`MariaDBArchiver` cible les bases par sélecteur `databases`, référence un
`BackupStorage` via `backupStorage.ref`, une `RetentionPolicy` et un Secret
`encryptionSecret` (`RESTIC_PASSWORD`). Il exécute deux tâches planifiées :

- **`fullBackup` :** capture un cliché de volume via `VolumeSnapshotter`
  et une `VolumeSnapshotClass` compatible (comme Longhorn ou Ceph).
- **`manifestBackup` :** archive les manifestes Kubernetes de la base.

Lors d'une reprise, un nouvel objet `MariaDB` définit `spec.init.archiver`
avec `fullDBRepository`, `encryptionSecret` et `recoveryTimestamp`. KubeDB
restaure la base complète précédente puis rejoue les binlogs archivés.

## Branchement de base de données avec KubeDB Courier

Nouveauté majeure de `v2026.11.15`, la ressource `Branch`
(`courier.kubedb.com/v1alpha1`) crée un clone indépendant d'un cluster
MariaDB `12.3.2` Galera à partir de clichés CSI Copy-on-Write sur Ceph RBD.

Chaque branche dispose de sa propre ressource `MariaDB`, de ses PVC clonés,
de son Service et de son Secret d'accès. Les lectures et écritures sur la
branche restent totalement isolées de la base source.

```mermaid
flowchart TB
    subgraph Local["Mode Local (meme cluster, autre namespace)"]
        LSrc["Source demo/mariadb-source (Ceph RBD)"]
        LBr["Branch (mode: Local)"]
        LSnap["VolumeSnapshot CSI importe en dev"]
        LTgt["Cible dev/mariadb-dev (PVC CoW)"]
        LSrc --> LSnap
        LBr --> LSnap
        LSnap --> LTgt
    end

    subgraph Cross["Mode Cross-Cluster (OCM Initiator et Creator)"]
        CSrc["Cluster source (Branch Initiator)"]
        Hub["Hub OCM (BranchWork et ManifestWork)"]
        CTgt["Cluster cible (Branch Creator)"]
        Ceph["Backend Ceph RBD partage reseau"]
        CSrc --> Hub
        Hub --> CTgt
        CSrc -.->|"Snapshot CSI"| Ceph
        Ceph -.->|"Clone CoW"| CTgt
    end
```

![Branchement de base de données avec KubeDB Courier diagram 2](../../assets/diagrams/04-explications-vue-architecture-architecture-sauvegarde-pitr-branching-d2.png)

Le cycle de vie d'une branche intègre quatre mécanismes d'entreprise :

- **Isolation des accès (`spec.resetRootPassword: true`) :** Courier crée
  un `MariaDBOpsRequest` de type `RotateAuth` sur la cible avant de passer
  la branche à l'état `Ready`. Le mot de passe source reste refusé.
- **Préparation des données (`spec.postActions[]`) :** Courier exécute des
  Jobs Kubernetes séquentiels dans le namespace cible pendant la phase
  `ActionsRunning` pour anonymiser les PII ou supprimer des tables.
- **Rafraîchissement planifié (`spec.schedule.cron`) :** à chaque échéance,
  Courier capture un cliché neuf, met la cible en pause et remplace ses PVC.
  Il relance ensuite la rotation root et les post-actions, puis incrémente
  `refreshGeneration` selon `spec.historyLimit`.
- **Politiques et TLS :** `deletionPolicy: Delete` nettoie toute la cible à
  la suppression de la `Branch`, tandis que `Orphan` conserve une base
  autonome. Si la source utilise TLS, `spec.target.issuerRef` génère des
  certificats propres à la branche.

Les applications consommatrices attendent toujours `status.phase: Ready`
sur l'objet `Branch`, et non uniquement sur l'objet `MariaDB` cible. Ce
signal garantit la fin de la rotation de mot de passe et des post-actions.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Sauvegarde KubeStash | [Sauvegarder et restaurer avec KubeStash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-kubestash.md) |
| Sauvegarde Stash | [Sauvegarder et restaurer avec Stash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-stash.md) |
| Archivage PITR | [Configurer l'archivage continu et la reprise PITR](../../02-guides-pratiques/exploitation/configurer-pitr-s3-et-nfs.md) |
| Branchement Courier | [Créer et rafraîchir des branches MariaDB](../../02-guides-pratiques/exploitation/creer-et-rafraichir-branches-mariadb.md) |
| Sécurité des branches | [Isoler les accès et post-actions de branche](../../02-guides-pratiques/securite/isoler-identifiants-branche-et-post-actions.md) |
| Spécifications sauvegarde/PITR | [Référence sauvegarde, restauration et PITR](../../03-reference/configuration/specification-sauvegarde-et-pitr.md) |
| Spécification Branch | [Spécification de la CRD Branch](../../03-reference/configuration/specification-crd-branch.md) |
| Arbitrage protection | [ADR-002 : Stratégie de protection et de clonage](../decisions-architecture/adr-002-kubestash-stash-pitr-branching.md) |
