# Matrice de dépannage de l'opérateur KubeDB (installation, webhooks, licences)

Référence de diagnostic pour l'installation, les mises à jour de CRD, les
webhooks et ArgoCD. Cette matrice couvre aussi les registres air-gapped, les
licences, `SYS_NICE` et les branches Courier.

## 1. Commandes de diagnostic rapide de l'opérateur

| Contrôle | Commande | Résultat attendu |
| :--- | :--- | :--- |
| Vérifier les 4 pods opérateur | `kubectl get pods -A -l app.kubernetes.io/instance=kubedb` | `provisioner`, `ops-manager`, `autoscaler` et `webhook-server` en état `Running` (`1/1`) |
| Vérifier les CRD enregistrés | `kubectl get crd -l app.kubernetes.io/name=kubedb` | Liste complète des groupes `kubedb.com`, `catalog`, `ops`, `autoscaling` |
| Détecter la version Helm installée | `helm ls -A \| grep kubedb` | Release `kubedb` dans l'espace de noms `kubedb` avec `CHART` `kubedb-v2026.11.15` |
| Détecter la version binaire du pod | `kubectl exec <pod> -c operator -n kubedb -- /operator version` | Affiche `Version`, `GitTag`, `CommitHash`, `GoVersion` et `Platform` |
| Contrôler les images réécrites (air-gapped) | `helm template kubedb <chart> ... \| grep 'image:' \| sort \| uniq` | Toutes les lignes commencent par le FQDN du registre privé |

## 2. Matrice symptômes, causes racines et remédiations

| Symptôme / Message d'erreur | Cause racine | Vérification | Guide de remédiation |
| :--- | :--- | :--- | :--- |
| `Forbidden` à la création de `ClusterRole` ou CRD sur GKE | Le compte GKE courant ne détient pas le rôle `cluster-admin` requis pour installer l'opérateur | `kubectl auth can-i create clusterrole` | [Activer les NetworkPolicies et le RBAC MySQL](../../02-guides-pratiques/securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) |
| Expiration (`timeout`) d'appel vers le webhook d'admission sur cluster GKE privé | Le pare-feu GKE privé autorise `443/tcp` et `10250/tcp` mais bloque `8443/tcp` des nœuds maîtres vers les nœuds travailleurs | `kubectl get validatingwebhookconfigurations \| grep kubedb` et journaux `kube-apiserver` | [Activer les NetworkPolicies et le RBAC MySQL](../../02-guides-pratiques/securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) |
| Erreur `unknown field` sur `PetSet`, `PlacementPolicy`, `Recommendation`, `MaintenanceWindow` ou `Branch` | Helm ignore la mise à jour des CRD déjà installés dans le cluster | `kubectl get crd <crd> -o jsonpath='{.metadata.resourceVersion}'` | [Mettre à jour l'opérateur KubeDB et les CRD](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Conflit de propriété lors de `kubectl apply` sur les CRD `petsets` ou `placementpolicies` | Changement de gestionnaire de champs sans drapeaux server-side apply | Réappliquer avec `--server-side --force-conflicts` | [Mettre à jour l'opérateur KubeDB et les CRD](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Bases existantes en version dépréciée non réconciliées après `helm upgrade` | `kubedb-catalog.skipDeprecated` vaut `true` par défaut et omet les versions marquées dépréciées | `helm get values kubedb -n kubedb` | [Mettre à jour l'opérateur KubeDB](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Échec de mise à jour directe depuis `v2021.01.26` (`v0.16.x`) ou depuis `kube-system` | Ancienne séparation en charts multiples (`community`, `enterprise`, `catalog`) ou espace de noms hérité | `helm ls -A \| grep kubedb` | [Mettre à jour l'opérateur KubeDB](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Application ArgoCD `kubedb` ou `license-proxyserver` bloquée en `OutOfSync` | Rotation dynamique des Secrets TLS, des `caBundle` webhooks/`APIService` et des annotations `reload` | Comparer le diff dans l'interface ArgoCD sur `/data`, `.webhooks[].clientConfig.caBundle` et `/spec/template/metadata/annotations/reload` | [Déployer l'opérateur avec ArgoCD, FluxCD ou OpenShift](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-gitops-openshift.md) |
| Conflit de propriété RBAC sur `ace-user-roles` dans ArgoCD | Le sous-chart `ace-user-roles` reste activé dans l'application `kubedb` alors qu'il existe déjà dans `kubeops` | Vérifier `ace-user-roles.enabled: false` dans les valeurs ArgoCD de `kubedb` | [Déployer l'opérateur avec ArgoCD, FluxCD ou OpenShift](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-gitops-openshift.md) |
| `ImagePullBackOff` en environnement déconnecté (Air-Gapped) | `global.registryFQDN` omis ou clé `proxies.*` manquante sur `kubedb-catalog` et `kubedb-kubestash-catalog` (notamment `proxies.dockerHub` pour `docker.io/mariadb/maxscale` et `docker.io/tianon/toybox`) | `kubectl describe pod <pod> -n kubedb` et `helm template ... \| grep 'image:'` | [Installer l'opérateur en environnement déconnecté](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-air-gapped.md) |
| `x509: certificate signed by unknown authority` au tirage d'image privée | Domaine du registre privé à certificat auto-signé absent de `global.insecureRegistries[]` | `kubectl describe pod <pod> -n kubedb` | [Installer l'opérateur en environnement déconnecté](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-air-gapped.md) |
| Pods opérateur en erreur de licence ou Secret `<release>-license` expiré | Licence absente, expirée ou jeton `platform.token` invalide sur `license-proxyserver` (`kubeops`) | `kubectl get secret -n kubedb \| grep license` et `kubectl get apiservice v1alpha1.proxyserver.licenses.appscode.com` | [Renouveler la licence sans coupure](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Message `mbind: Operation not permitted` dans les journaux d'un pod MySQL | Le profil de sécurité retire la capacité noyau `SYS_NICE` requise par MySQL pour l'affinité CPU | `kubectl logs <mysql-pod> -c mysql -n demo` | [Activer les NetworkPolicies et le RBAC MySQL](../../02-guides-pratiques/securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) |
| `Branch` Courier en phase `Failed` avec Job de post-action suspendu | Erreur SQL ou script dans `spec.postActions[]`. Courier suspend le Job et conserve le pod en échec jusqu'à correction de `spec` | `kubectl get branch <nom> -o jsonpath='{.status.conditions}'` et `kubectl logs job/<job>` | [Isoler les identifiants de branche et post-actions](../../02-guides-pratiques/securite/isoler-identifiants-branche-et-post-actions.md) |
| `Branch` bloqué en `Snapshotting` / `Cloning` ou erreur OCM multi-cluster | `StorageClass` sans CoW (`hostPath`, `local-path`), `VolumeSnapshotClass` absente ou backend Ceph RBD non partagé entre `source` et `target` | `kubectl get volumesnapshotclass` et `kubectl --context hub -n source get branchwork` | [Configurer Courier pour le branchement et la migration](../../02-guides-pratiques/deploiement/configurer-courier-branching-et-migration.md) |
| `Recommendation` bloquée en `Pending` ou `Waiting` | `spec.requireExplicitApproval: true` (mises à jour de version), aucune fenêtre par défaut ou `days` et `dates` vides | `kubectl get recommendation <nom> -n demo -o jsonpath='{.status}'` | [Activer Supervisor et configurer les recommandations](../../02-guides-pratiques/deploiement/configurer-supervisor-et-recommandations.md) |

## 3. Règles `ignoreDifferences` obligatoires sous ArgoCD

Le tableau suivant répertorie les champs mutés à l'exécution à exclure de la
comparaison ArgoCD sur les applications `license-proxyserver` et `kubedb`.

| Application ArgoCD | Ressource (`kind`) | Noms concernés | Chemin JSON / JQ ignoré |
| :--- | :--- | :--- | :--- |
| `license-proxyserver` | `Secret` | `license-proxyserver-apiserver-cert` (`kubeops`) | `/data` |
| `license-proxyserver` | `APIService` | `v1alpha1.proxyserver.licenses.appscode.com` | `/spec/caBundle` |
| `kubedb` | `Secret` | `kubedb-kubedb-webhook-server-cert`, `kubedb-petset-cert`, `kubedb-sidekick-cert` (`kubedb`) | `/data` |
| `kubedb` | `MutatingWebhookConfiguration` | `mutators.petset.appscode.com`, `mutators.kubedb.com`, `mutators.autoscaling.kubedb.com`, `mutators.elasticsearch.kubedb.com`, `mutators.schema.kubedb.com` | `.webhooks[].clientConfig.caBundle` |
| `kubedb` | `ValidatingWebhookConfiguration` | `validators.autoscaling.kubedb.com`, `validators.elasticsearch.kubedb.com`, `validators.kubedb.com`, `validators.ops.kubedb.com`, `validators.petset.appscode.com`, `validators.schema.kubedb.com` | `.webhooks[].clientConfig.caBundle` |
| `kubedb` | `StatefulSet` | `kubedb-kubedb-autoscaler`, `kubedb-kubedb-ops-manager`, `kubedb-kubedb-provisioner` (`kubedb`) | `/spec/template/metadata/annotations/reload` |
| `kubedb` | `Deployment` | `kubedb-kubedb-webhook-server`, `kubedb-petset`, `kubedb-sidekick` (`kubedb`) | `/spec/template/metadata/annotations/reload` |

## 4. Comportement de reprise des échecs de branche Courier

| Situation d'échec | Comportement de Courier | Action requise |
| :--- | :--- | :--- |
| Échec terminal d'un Job `spec.postActions[]` | Passe la `Branch` en `Failed` et suspend le Job (conserve le pod et ses journaux selon la rétention Job) | Corriger `spec.postActions[]` et réappliquer la `Branch` |
| Échec sur une `Branch` ponctuelle (sans `spec.schedule.cron`) | Reste en phase `Failed` sans boucle automatique | Corriger la configuration en cause et réappliquer le manifeste |
| Échec transitoire sur une `Branch` planifiée (`spec.schedule.cron`) | Réessaie automatiquement après un délai d'environ 1 minute (un échec pendant l'instantané laisse la base cible active) | Inspecter `status.conditions`, `status.history` et les objets cibles |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Phases de statut et erreurs MariaDB, OpsRequest et KubeStash | [Matrice des phases de statut, erreurs et remédiations](matrice-phases-et-erreurs.md) |
| Configurer les NetworkPolicies, GKE et `SYS_NICE` | [Activer les NetworkPolicies de l'opérateur et le RBAC MySQL](../../02-guides-pratiques/securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) |
| Mettre à jour les CRD, l'opérateur et la licence | [Mettre à jour l'opérateur KubeDB et renouveler la licence](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
