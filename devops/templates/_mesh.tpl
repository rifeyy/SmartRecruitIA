{{- define "sr.mesh.volumes" -}}
- name: identity
  secret: {secretName: identity-{{ . }}, defaultMode: 0440}
- name: tunnels
  configMap: {name: mesh-{{ . }}}
- name: proxy-tmp
  emptyDir: {}
{{- end }}

{{- define "sr.mesh.proxy" -}}
- name: mtls
  restartPolicy: Always
  image: "{{ .Values.prefix }}-web:{{ .Values.tag }}"
  command: ["nginx", "-e", "stderr", "-c", "/mesh/nginx.conf", "-g", "daemon off;"]
  securityContext:
    runAsUser: 101
    runAsNonRoot: true
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities: {drop: [ALL]}
  resources:
    requests: {cpu: 10m, memory: 8Mi}
    limits: {memory: 64Mi}
  startupProbe:
    exec: {command: ["sh", "-c", "test -s /tmp/stream.pid"]}
    periodSeconds: 2
    failureThreshold: 30
  volumeMounts:
    - {name: identity, mountPath: /pki, readOnly: true}
    - {name: tunnels, mountPath: /mesh, readOnly: true}
    - {name: proxy-tmp, mountPath: /tmp}
{{- end }}
