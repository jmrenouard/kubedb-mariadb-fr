# Cycle de vie de l'opérateur MySQL et parité architecturale avec MariaDB

Au sein de KubeDB `v2026.11.15`, les contrôleurs MySQL (`v0.62.0`) et
MariaDB (`v0.53.0`) partagent le même socle de réconciliation tout en
conservant des mécanismes propres à chaque moteur SQL.

Cette analyse compare leurs cycles de vie, catalogues de versions et
topologies haute disponibilité. Elle détaille aussi les capacités propres à
MySQL, dont les schémas multi-locataires avec KubeVault.

## Cycle de vie d'une ressource MySQL

La ressource `MySQL` (`kubedb.com/v1`, ou `kubedb.com/v1alpha2` sur les
installations antérieures ou égales à `v2024.6.4`) pilote l'ensemble des
objets Kubernetes nécessaires au moteur.

![Cycle de vie MySQL KubeDB](../../assets/architecture/mysql-lifecycle.png)

Lors de la création d'un objet `MySQL`, le webhook
`mysql.validators.kubedb.com` contrôle le manifeste avant sa prise en charge
par le Provisioner et l'Ops-Manager.

- **Charge de travail et stockage :** un `PetSet` orchestre les pods avec
  des PVC dynamiques en mode `Durable` (défaut) ou `emptyDir` en mode
  `Ephemeral`.
- **Services et découverte :** KubeDB crée un Service principal, un Service
  headless `<nom>-pods`, un Service de gouvernance `kubedb` et un
  `AppBinding` de type `kubedb.com/mysql`.
- **Authentification et RBAC :** si `spec.authSecret` reste vide, KubeDB
  génère `<nom>-auth`. Si `serviceAccountName` référence un compte existant,
  l'opérateur le réutilise sans modifier ses droits RBAC.
- **Garde-fous d'admission :** le webhook bloque `MYSQL_ROOT_PASSWORD`,
  `MYSQL_ALLOW_EMPTY_PASSWORD`, `MYSQL_RANDOM_ROOT_PASSWORD` et
  `MYSQL_ONETIME_PASSWORD`, ainsi que toute mutation des champs immuables.

Les champs `spec.authSecret`, `spec.init`, `spec.storageType`,
`spec.storage`, `nodeSelector` et `env` demeurent immuables après création.
Sur certains profils noyau restrictifs, MySQL journalise parfois
`mbind: Operation not permitted`, ce qui impose la capacité `SYS_NICE`.

La mise en pause (`spec.halted: true`) supprime le `PetSet` et les Services
en conservant les PVC et Secrets, et force la politique `Halt`. Les quatre
politiques de `spec.deletionPolicy` (`DoNotTerminate`, `Halt`, `Delete` par
défaut et `WipeOut`) suivent la même sémantique que MariaDB.

## Comparaison des pipelines de réconciliation MySQL et MariaDB

Les deux moteurs convergent sur les mêmes contrôleurs transverses
(Provisioner, Ops-Manager, Autoscaler, Courier et Supervisor), mais
divergent sur le clustering et la gestion de schémas.

```mermaid
flowchart LR
    subgraph Shared["Plan de controle unifie KubeDB v2026.11.15"]
        CTRL["Provisioner, Ops-Manager, Autoscaler et Courier"]
        SCH["Schema Manager (v0.45.0) et KubeVault"]
    end

    subgraph MySQLPath["Pipeline MySQL (v0.62.0)"]
        MYCR["MySQL + MySQLVersion (9.7.1)"]
        MYHA["Group Replication, InnoDB Cluster et Semi-Sync"]
        MYDB["MySQLDatabase (multitenancy par schema)"]
        MYCR --> MYHA
        SCH --> MYDB
        MYDB --> MYCR
    end

    subgraph MariaPath["Pipeline MariaDB (v0.53.0)"]
        MDCR["MariaDB + MariaDBVersion (12.3.2 et 11.8.5 LTS)"]
        MDHA["Galera, Galera distribue OCM et MaxScale"]
        MDCR --> MDHA
    end

    CTRL --> MYCR
    CTRL --> MDCR
```

![Comparaison des pipelines de réconciliation MySQL et MariaDB diagram 1](../../assets/diagrams/04-explications-vue-architecture-cycle-de-vie-operateur-mysql-et-parite-mariadb-d1.png)

## Découplage des images par catalogue (`MySQLVersion` et `MariaDBVersion`)

Les deux moteurs externalisent les références d'images dans des CRD dédiées
du groupe `catalog.kubedb.com/v1alpha1`. Ce découplage permet de corriger
une image ou d'utiliser une image privée sans recompiler l'opérateur.

Le catalogue `MySQLVersion` de `v2026.11.15` expose 15 versions de
`5.7.42-debian` jusqu'à `9.7.1`, incluant les lignées `8.0.x`,
`8.0.31-innodb`, `8.4.8` LTS et `9.x`. Chaque entrée référence les images
`db`, `coordinator`, `exporter`, `initContainer` et `tools`.

En mode Group Replication, `MySQLVersion` ajoute
`spec.replicationModeDetector.image` pour identifier le membre primaire. Ce
catalogue inclut `spec.updateConstraints` avec des règles `allowlist` et
`denylist` par mode (`standalone`, `groupReplication`).

De son côté, `MariaDBVersion` publie 15 versions jusqu'à `12.3.2`
(`mariadb:12.3.2-noble`), incluant l'image `maxscale` (`24.02.4`) et les
tâches `archiver` et `stash`. Sur les deux moteurs, `spec.deprecated: true`
interdit tout nouveau déploiement sur une version obsolète.

## Parité architecturale entre MySQL et MariaDB

Le tableau suivant synthétise les points de convergence et les écarts
structurants entre les deux opérateurs dans KubeDB `v2026.11.15`.

| Dimension | Opérateur MySQL (`v0.62.0`) | Opérateur MariaDB (`v0.53.0`) |
| :--- | :--- | :--- |
| **Version catalogue maximale** | `9.7.1` (15 versions depuis `5.7.42-debian`) | `12.3.2` (15 versions, `11.8.5` LTS MaxScale) |
| **Modes haute disponibilité** | Group Replication, InnoDB Cluster (`mysql-router-init` `v0.47.0`), Semi-Synchronous, Read Replicas | Galera `wsrep`, `MariaDBReplication` + MaxScale, Galera distribué OCM et KubeSlice |
| **Protection quorum** | `PodDisruptionBudget` maintenant la majorité du groupe | `PodDisruptionBudget` et quorum Galera ou `ReplicationMonitor` MaxScale |
| **Schémas multi-locataires** | `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) + KubeVault | Non disponible via Schema Manager |
| **Opérations Day-2** | `MySQLOpsRequest` (dont `VerticalScaling` `InPlace` ou `Restart`, `ArchiverRestore`) | `MariaDBOpsRequest` (dont `VerticalScaling` `InPlace` ou `Restart`, `ArchiverRestore`) |
| **Autoscaling** | `MySQLAutoscaler` (CPU/mémoire VPA et stockage `Online`/`Offline`) | `MariaDBAutoscaler` (CPU/mémoire VPA et stockage intégré `storage-metrics-server`) |
| **TLS `cert-manager`** | Aliases `server`, `client`, `metrics-exporter` (`requireSSL`) | Aliases `server`, `client`, `archiver`, `metrics-exporter` (`requireSSL`) |
| **Migration et branchement** | `MySQLMigration` (schema, snapshot parallèle, CDC) et Courier `Branch` | `MariaDBMigration` (schema, snapshot parallèle, CDC) et Courier `Branch` |
| **Clé Secret d'accès** | `username` (`root`) et `password` (ou `user` sur anciens exemples) | `username` (`root`) et `password` |

L'objet `AppBinding` (`appcatalog.appscode.com/v1alpha1`) présente une
parité complète entre `kubedb.com/mysql` et `kubedb.com/mariadb`. Il expose
le Service port `3306` (ou URL externe), le Secret d'accès et le bundle CA
TLS aux consommateurs comme KubeStash, Stash et Courier.

Sur `VerticalScaling`, les deux moteurs prennent en charge le mode
`InPlace` via `pods/resize` sans redémarrage. Si le nœud manque de capacité
(ou sur MariaDB distribué OCM), l'opérateur se replie sur `Restart`.

## Multitenancy déclaratif MySQL avec `MySQLDatabase` et KubeVault

L'écosystème MySQL dispose d'une brique architecturale propre : la
ressource `MySQLDatabase` (`schema.kubedb.com/v1alpha1`), réconciliée par
le sous-chart `kubedb-schema-manager` (`v0.45.0`).

Au lieu de déployer une instance `MySQL` complète par application, les
équipes mutualisent un serveur `MySQL` partagé. Chaque base logique et ses
identifiants restent isolés de manière déclarative.

- **Référence serveur et schéma (`spec.database`) :** cible un objet
  `MySQL` via `serverRef` (même espace de noms ou autre espace autorisé
  par `allowedSchemas`) et configure `name`, `characterSet`, `encryption` et
  `readOnly`.
- **Délégation des accès à KubeVault (`spec.vaultRef`) :** associe un
  serveur Vault pour émettre des identifiants dynamiques temporaires sans
  partager le mot de passe `root`.
- **Politique d'accès (`spec.accessPolicy`) :** définit les `subjects`
  Kubernetes autorisés (par exemple un `ServiceAccount`) et la durée de vie
  `defaultTTL` des identifiants générés.
- **Amorçage et cycle de vie (`spec.init`, `spec.deletionPolicy`) :**
  initialise la base logique par script SQL (`ConfigMap` ou `Secret`) ou
  cliché `Repository`, puis contrôle sa suppression.

Cette séparation réduit le nombre de pods et de PVC sur les clusters
multi-équipes tout en appliquant des identifiants éphémères gérés par Vault.

## Évolutions convergentes de la version `v2026.11.15`

La version `v2026.11.15` aligne plusieurs capacités critiques entre
`kubedb/mysql` (`v0.62.0`), `kubedb/mariadb` (`v0.53.0`) et
`kubedb/apimachinery` (`v0.69.0`).

- **Défauts SCC OpenShift automatiques :** les deux opérateurs dérivent
  désormais les valeurs `UID`, `GID` et `fsGroup` depuis les plages SCC de
  l'espace de noms OpenShift sans configuration manuelle.
- **Reconfiguration automatique (`auto reconfigure`) :** MySQL et MariaDB
  évaluent la nature des paramètres modifiés et évitent les redémarrages
  superflus lorsque le changement s'applique à chaud.
- **Opération `ArchiverRestore` :** les deux moteurs restaurent par
  `OpsRequest` depuis l'archiveur PITR. `mysql-archiver` (`v0.30.0`) tourne
  les binlogs par intervalle et `mariadb-archiver` (`v0.29.0`) fiabilise le
  rejeu.
- **Spécificités MariaDB `v0.53.0` :** le Service primaire sur MariaDB ou
  MaxScale devient optionnel. La mise à l'échelle verticale calcule par
  défaut les ressources de l'exporter.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Cycle de vie MariaDB | [Cycle de vie et architecture de sécurité MariaDB](cycle-de-vie-kubedb-mariadb.md) |
| Architecture opérateur | [Architecture globale de l'opérateur KubeDB](architecture-operateur-kubedb-mysql-mariadb.md) |
| Spécifications CRD MySQL | [Spécifications MySQL, MySQLVersion et MySQLDatabase](../../03-reference/configuration/specification-operateur-mysql-et-schema.md) |
| Compatibilité et versions | [Matrice de compatibilité et sous-charts (v2026.11.15)](../../03-reference/architecture-specs/matrice-compatibilite-et-sous-charts-operateur.md) |
| Tutoriel MySQL 9.7.1 | [Démarrage rapide MySQL 9.7.1 autonome](../../01-tutoriels/06-demarrage-rapide-mysql-autonome.md) |
