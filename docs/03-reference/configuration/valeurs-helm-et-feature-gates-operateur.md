# Valeurs Helm, Feature Gates et paramètres air-gapped de l'opérateur KubeDB

Spécification exhaustive des valeurs Helm du chart `kubedb` `v2026.11.15`, des
32 drapeaux `global.featureGates`, des 9 proxies de registre, de Courier,
d'OpenShift et des rôles RBAC `ace-user-roles`.

## 1. Valeurs globales du chart `kubedb` (`values.yaml`)

| Clé Helm | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `nameOverride` | `string` | `""` | Remplace le nom court du chart dans les ressources générées |
| `fullnameOverride` | `string` | `""` | Remplace le nom complet des ressources générées |
| `global.license` | `string` | `""` | Contenu de la licence KubeDB (injecté via `--set-file global.license=<fichier>`) |
| `global.licenseSecretName` | `string` | `""` | Nom d'un Secret existant contenant la licence sous la clé `key.txt` |
| `global.registry` | `string` | `""` | Espace de noms de registre Docker utilisé pour tirer les images KubeDB |
| `global.registryFQDN` | `string` | `""` | Hôte FQDN du registre privé réécrivant `${registryFQDN}/${registry}/${image}` |
| `global.insecureRegistries` | `[]string` | `[]` | Liste des registres privés utilisant un certificat TLS auto-signé |
| `global.imagePullSecrets` | `[]object` | `[]` | Secrets de tirage pré-créés dans l'espace de noms (`global.imagePullSecrets[0].name`) |
| `global.versionConfigMap` | `string` | `"kubedb-active-versions"` | Nom du `ConfigMap` listant les versions actives du catalogue |
| `global.monitoring.agent` | `string` | `""` | Agent de supervision : `prometheus.io`, `prometheus.io/operator` ou `prometheus.io/builtin` |
| `global.monitoring.serviceMonitor.labels` | `map[string]string` | `monitoring.appscode.com/prometheus: auto` | Labels appliqués aux objets `ServiceMonitor` (uniquement avec `prometheus.io/operator`) |
| `global.maxConcurrentReconciles` | `int` | `0` | Nombre maximal de réconciliations parallèles (`0` laisse la valeur binaire par défaut `2`) |
| `global.nodeSelector` | `map[string]string` | `kubernetes.io/os: linux` | Sélecteur de nœuds appliqué aux pods opérateur |
| `global.tolerations` | `[]object` | `[]` | Tolérances d'ordonnancement des pods opérateur |
| `global.affinity` | `object` | `{}` | Règles d'affinité des pods opérateur |
| `global.waitForWebhook` | `bool` | `true` | Attend la disponibilité du webhook avant la fin du déploiement |
| `global.networkPolicy.enabled` | `bool` | `false` | Active la génération des politiques réseau opérateur et bases de données |
| `global.networkPolicy.flavor` | `string` | `"kubernetes"` | API de politique réseau générée : `kubernetes` ou `cilium` |
| `global.distro.openshift` | `bool` | `false` | Active les adaptations OpenShift (détecté automatiquement via `project.openshift.io/v1`) |
| `global.distro.ubi` | `string` | `""` | Sélectionne la variante d'images Red Hat UBI (`"operator"` sur OpenShift) |
| `global.skipCleaner` | `bool` | `false` | Désactive les hooks de nettoyage Helm (passer à `true` avec `helm template \| kubectl apply`) |
| `registryFQDN` | `string` | `"ghcr.io"` | Hôte de registre par défaut au niveau racine du chart |
| `imagePullSecrets` | `[]object` | `[]` | Secrets de tirage au niveau racine |
| `imagePullPolicy` | `string` | `"IfNotPresent"` | Politique de téléchargement des images conteneur |
| `podLabels` | `map[string]string` | `{}` | Labels ajoutés aux pods du chart racine |
| `podSecurityContext` | `object` | `{}` | Contexte de sécurité au niveau pod (`fsGroup`) |
| `nodeSelector` / `tolerations` / `affinity` | `object` / `[]object` | `{}` / `[]` / `{}` | Règles de placement au niveau racine |
| `tester.registry` / `.repository` / `.tag` | `string` | `appscode` / `kubectl-nonroot` / `"1.34"` | Image de test Helm (`runAsNonRoot: true`, UID `65534`, `readOnlyRootFilesystem: true`, `RuntimeDefault`, `drop: ["ALL"]`) |

## 2. Drapeaux `global.featureGates.*` (32 moteurs)

Le chart active 7 moteurs par défaut (`Elasticsearch`, `Kafka`, `MariaDB`,
`MongoDB`, `MySQL`, `Postgres`, `Redis`) et désactive les 25 autres.

| Clé `global.featureGates.<Moteur>` | Défaut | Périmètre MySQL / MariaDB |
| :--- | :--- | :--- |
| `MySQL` | `true` | Requis pour l'opérateur MySQL et `MySQLVersion` |
| `MariaDB` | `true` | Requis pour l'opérateur MariaDB et `MariaDBVersion` |
| `Elasticsearch` | `true` | Désactiver (`false`) pour un déploiement strictement MySQL/MariaDB |
| `Kafka` | `true` | Désactiver (`false`) pour un déploiement strictement MySQL/MariaDB |
| `MongoDB` | `true` | Désactiver (`false`) pour un déploiement strictement MySQL/MariaDB |
| `Postgres` | `true` | Désactiver (`false`) pour un déploiement strictement MySQL/MariaDB |
| `Redis` | `true` | Désactiver (`false`) pour un déploiement strictement MySQL/MariaDB |
| `Aerospike`, `Cassandra`, `ClickHouse`, `DB2`, `DocumentDB`, `Druid`, `Etcd`, `HanaDB`, `Hazelcast`, `Ignite`, `Memcached`, `Milvus`, `MSSQLServer`, `Neo4j`, `Oracle`, `PerconaXtraDB`, `PgBouncer`, `Pgpool`, `ProxySQL`, `Qdrant`, `RabbitMQ`, `Singlestore`, `Solr`, `Weaviate`, `ZooKeeper` | `false` | Désactivés par défaut |

Exemple de fichier `values.yaml` activant uniquement MySQL et MariaDB :

```yaml
# Restrict KubeDB operator controllers and catalogs to MySQL and MariaDB only.
global:
  featureGates:
    MySQL: true
    MariaDB: true
    Elasticsearch: false
    Kafka: false
    MongoDB: false
    Postgres: false
    Redis: false
```

## 3. Paramètres de catalogues et matrice des 9 proxies air-gapped

### Options de filtrage de `kubedb-catalog`

| Clé Helm | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `kubedb-catalog.enabled` | `bool` | `true` | Active la publication des CRD de catalogue (`MySQLVersion`, `MariaDBVersion`) |
| `kubedb-catalog.skipDeprecated` | `bool` | `true` | Ignore les versions dépréciées. Passer à `false` pendant une mise à jour pour préserver les bases existantes |
| `kubedb-catalog.enableVersions.MySQL` | `[]string` | `[]` | Liste d'autorisation optionnelle limitant les objets `MySQLVersion` installés |
| `kubedb-catalog.enableVersions.MariaDB` | `[]string` | `[]` | Liste d'autorisation optionnelle limitant les objets `MariaDBVersion` installés |
| `kubedb-kubestash-catalog.enabled` | `bool` | `true` | Active la publication des tâches de sauvegarde KubeStash |

### Table complète des 9 proxies de registre

Les sous-charts `kubedb-catalog` et `kubedb-kubestash-catalog` exposent chacun
les 9 clés `proxies.*` suivantes. Appliquez les mêmes valeurs sur les deux
sous-charts en environnement déconnecté.

| Clé `proxies.<nom>` | Registre amont remplacé | Images et moteurs concernés |
| :--- | :--- | :--- |
| `proxies.ghcr` | `ghcr.io` | Opérateur KubeDB, catalogues, images `ghcr.io/appscode-images/mysql` et `mariadb`, plugins `kubedb` |
| `proxies.dockerHub` | `docker.io` | Utilitaire opérateur `docker.io/tianon/toybox`, `docker.io/mariadb/maxscale`, Elasticsearch, ClickHouse, Neo4j, Percona MongoDB |
| `proxies.dockerLibrary` | `docker.io/library` | Utilitaires standards (`busybox`) et images officielles Docker Library |
| `proxies.quay` | `quay.io` | Images hébergées sur Quay |
| `proxies.kubernetes` | `registry.k8s.io` | Conteneur d'initialisation `registry.k8s.io/git-sync` |
| `proxies.microsoft` | `mcr.microsoft.com` | Microsoft SQL Server |
| `proxies.appscode` | `r.appscode.com` | Images internes AppsCode |
| `proxies.oracle` | `container-registry.oracle.com` | Oracle Database |
| `proxies.weaviate` | `cr.weaviate.io` | Weaviate |

## 4. Images obligatoires de l'opérateur et ressources air-gapped

### Espaces de noms de registre et images obligatoires

Un déploiement air-gapped réplique les 5 espaces de noms de base suivants :
`ghcr.io/appscode`, `ghcr.io/appscode-images`, `ghcr.io/appscode-charts`,
`ghcr.io/kubedb` et `registry.k8s.io/git-sync` (plus `docker.io` pour `toybox`
et MaxScale).

| Catégorie | Images exactes |
| :--- | :--- |
| Opérateur obligatoire (`ghcr.io/appscode`) | `ghcr.io/appscode/kubectl-nonroot`, `ghcr.io/appscode/petset`, `ghcr.io/appscode/sidekick` |
| Opérateur obligatoire (`ghcr.io/kubedb`) | `ghcr.io/kubedb/kubedb-crd-manager`, `ghcr.io/kubedb/kubedb-provisioner`, `ghcr.io/kubedb/kubedb-ops-manager`, `ghcr.io/kubedb/kubedb-autoscaler`, `ghcr.io/kubedb/kubedb-webhook-server` |
| Utilitaire opérateur (`docker.io`) | `docker.io/tianon/toybox` |
| Plugins moteur (MySQL et MariaDB) | `<moteur>-archiver`, `<moteur>-coordinator`, `<moteur>-csi-snapshotter-plugin`, `<moteur>-restic-plugin`, `mysql-router-init`, `xtrabackup-restic-plugin` |
| Serveurs et proxy | `ghcr.io/appscode-images/mysql`, `ghcr.io/appscode-images/mariadb`, `docker.io/mariadb/maxscale` |

### Listes d'images et scripts d'installation (`kubedb/installer@v2026.11.15`)

| Artefact du dépôt `installer` | Rôle |
| :--- | :--- |
| `catalog/imagelist.yaml` | Liste exhaustive de toutes les images opérateur et moteurs de la version |
| `catalog/scripts/operator/imagelist.yaml` | Liste minimale des composants opérateur (toujours requis) |
| `catalog/scripts/mysql/imagelist.yaml` | Liste minimale dédiée au moteur MySQL et ses plugins |
| `catalog/scripts/mariadb/imagelist.yaml` | Liste minimale dédiée au moteur MariaDB, ses plugins et MaxScale |
| `copy-images.sh` | Copie directe via `crane` vers `${IMAGE_REGISTRY}/<chemin-amont>` (sans préfixe `docker.io/library`) |
| `export-images.sh` | Exporte les images vers une archive unique `images.tar.gz` depuis un poste connecté |
| `import-images.sh` | Importe `images.tar.gz` dans le registre privé cible (`IMAGE_REGISTRY`) |
| `import-into-k3s.sh` | Charge `images.tar.gz` directement dans `containerd` sur k3s sans registre privé ni `global.registryFQDN` |

## 5. Paramètres Helm de KubeDB Courier (mono-cluster et OCM)

### Sous-chart `kubedb-courier` (mono-cluster)

Supprimez le préfixe `kubedb-courier.` si vous installez le chart Courier dans
une release Helm séparée.

| Clé Helm | Défaut | Description |
| :--- | :--- | :--- |
| `kubedb-courier.enabled` | `false` | Active le sous-chart Courier dans la release `kubedb` |
| `kubedb-courier.image.registry` | `kubedb` | Espace de noms d'image |
| `kubedb-courier.image.repository` | `kubedb-courier` | Dépôt d'image Courier |
| `kubedb-courier.image.tag` | Version du chart | Étiquette de version de l'image Courier |
| `kubedb-courier.registryFQDN` | `ghcr.io` | Hôte du registre conteneur |
| `kubedb-courier.resources` | `{}` | Requêtes et limites CPU/mémoire du conteneur Courier |
| `kubedb-courier.nodeSelector` / `.tolerations` / `.affinity` | `{}` / `[]` / `{}` | Règles d'ordonnancement du pod Courier |
| `kubedb-provisioner.operator.tag` | Version du chart | Étiquette d'image du provisioner compatible avec le branchement |

### Chart `kubedb-courier-addon-manager` `v0.8.0` (multi-cluster OCM)

Chart OCI hub : `oci://ghcr.io/appscode-charts/kubedb-courier-addon-manager`
(version `v0.8.0`). Désactivez `kubedb-courier.enabled=false` sur les clusters
gérés en conservant les CRD `branches.courier.kubedb.com` et
`branchworks.courier.kubedb.com`.

| Clé Helm | Défaut | Description |
| :--- | :--- | :--- |
| `image.registry` | `ghcr.io/kubedb` | Registre et espace de noms de l'image Courier partagée |
| `image.repository` | `kubedb-courier` | Dépôt de l'image partagée |
| `image.tag` | Version du chart | Étiquette partagée entre le manager hub et les agents |
| `manager.replicaCount` | `1` | Nombre de réplicas du manager sur le hub OCM |
| `manager.leaderElection` | `true` | Active l'élection de leader du manager |
| `manager.maxFeedbackWatch` | `100` | Limite de suivis par watch (au-delà, bascule en interrogation périodique) |
| `agent.installNamespace` | `kubedb` | Espace de noms des pods `courier-agent` sur les clusters gérés |
| `agent.image.registry` / `.repository` / `.tag` | Valeurs partagées | Surcharges optionnelles de l'image des agents |
| `agent.placement.name` | `""` | Nom d'un objet OCM `Placement` existant pour déploiement automatique |
| `agent.placement.namespace` | `open-cluster-management` | Espace de noms de l'objet `Placement` |
| `ocm.addonManager.namespace` | `open-cluster-management-hub` | Espace de noms du contrôleur OCM addon-manager |
| `ocm.addonManager.serviceAccountName` | `addon-manager-controller-sa` | Compte de service du contrôleur OCM addon-manager |
| `ocm.workAgent.namespace` | `open-cluster-management-agent` | Espace de noms de l'agent OCM work sur les clusters gérés |
| `ocm.workAgent.serviceAccountName` | `klusterlet-work-sa` | Compte de service de l'agent OCM work |

## 6. Paramètres `license-proxyserver` et `ace-user-roles`

### Chart `license-proxyserver` (`v2026.2.16`)

Déployé dans l'espace de noms `kubeops` depuis
`oci://ghcr.io/appscode-charts/license-proxyserver`, ce service distribue les
jetons de licence dans le cluster sans passer `--set-file global.license`.

| Clé Helm | Type | Défaut / Exemple | Description |
| :--- | :--- | :--- | :--- |
| `platform.baseURL` | `string` | `https://appscode.com` | URL de la plateforme de licence AppsCode |
| `platform.token` | `string` | `"<votre-jeton>"` | Jeton en ligne généré pour le serveur proxy de licence |
| `registryFQDN` | `string` | `ghcr.io` | Hôte du registre conteneur pour FluxCD et Helm |

### Sous-chart `ace-user-roles` (`enableClusterRoles.*`)

La version embarquée dans `kubedb` `v2026.11.15` est `v2026.6.12` (l'exemple
ArgoCD autonome utilise `v2026.2.16` dans `kubeops` avec
`ace-user-roles.enabled: false` dans l'application `kubedb`).

| Clé `ace-user-roles.enableClusterRoles.<nom>` | Défaut dans `kubedb` | Activation ArgoCD recommandée |
| :--- | :--- | :--- |
| `appcatalog` | `true` | `true` |
| `audit` | `true` | `true` |
| `kubedb` | `true` | `true` |
| `license-proxyserver` | `true` | `true` |
| `metrics` | `true` | `true` |
| `kubestash` | `false` | `true` si KubeStash est déployé |
| `kubevault` | `false` | `true` si KubeVault est déployé |
| `stash` | `false` | `true` si Stash est déployé |
| `ace`, `catalog`, `cert-manager`, `kubedb-ui`, `prometheus`, `secrets-store`, `virtual-secrets` | `false` | `false` |

## 7. Modes OpenShift et schéma de la ressource `Kubedb`

| Mode OpenShift | Source / Chart | Spécificité |
| :--- | :--- | :--- |
| Option A : chart standard + UBI | `oci://ghcr.io/appscode-charts/kubedb` (`v2026.11.15`) | `--set global.distro.openshift=true --set global.distro.ubi=operator` |
| Option B : charts certifiés Red Hat | `appscode/kubedb-certified-crds` puis `appscode/kubedb-certified` (`https://charts.appscode.com/stable/`) | `kubedb-certified` ne contient aucun CRD, installer `kubedb-certified-crds` en premier |
| Option C : OperatorHub | Ressource `Kubedb` (`installer.kubedb.com/v1`) appliquée via `oc apply` | Gère `spec.global.*` (`featureGates`, `license`, `licenseSecretName`, `networkPolicy`, `registry`, `registryFQDN`, `insecureRegistries`, `imagePullSecrets`) |

Schéma YAML valide de la ressource `Kubedb` (`installer.kubedb.com/v1`) limité
à MySQL et MariaDB :

```yaml
# OpenShift OperatorHub Kubedb installer CR scoped to MySQL and MariaDB.
apiVersion: installer.kubedb.com/v1
kind: Kubedb
metadata:
  name: kubedb
  namespace: kubedb
spec:
  global:
    featureGates:
      Elasticsearch: false
      Kafka: false
      MariaDB: true
      MongoDB: false
      MySQL: true
      Postgres: false
      Redis: false
    imagePullSecrets: []
    insecureRegistries: []
    license: ""
    licenseSecretName: "kubedb-license"
    networkPolicy:
      enabled: false
    registry: ""
    registryFQDN: ""
```

## Sections associées

| Thème | Page |
| :--- | :--- |
| Installer l'opérateur avec Helm 3 ou YAML | [Installer l'opérateur KubeDB avec Helm 3 ou YAML](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
| Déployer l'opérateur en environnement déconnecté | [Installer l'opérateur KubeDB en environnement déconnecté](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-air-gapped.md) |
| Déployer avec ArgoCD, FluxCD ou OpenShift | [Déployer l'opérateur KubeDB avec ArgoCD, FluxCD ou OpenShift](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-gitops-openshift.md) |
| Consulter la liste des 16 sous-charts | [Matrice de compatibilité et sous-charts](../architecture-specs/matrice-compatibilite-et-sous-charts-operateur.md) |
