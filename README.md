# Monitoramento Industrial IoT

Demo funcional de um pipeline de telemetria com simulador, MQTT, PostgreSQL, API FastAPI e dashboard React. Os dados são sintéticos; hardware físico é opcional.

## Objetivo

Demonstrar integração de dispositivo/broker, ingestão de mensagens, armazenamento temporal, API e dashboard sem conectar o protótipo a funções de controle de máquina.

## Escopo do MVP

- Simulador publicando telemetria de um equipamento em tópico MQTT.
- Cadastro de equipamento e sensores com unidade e limites de demonstração.
- Consumidor que valida e persiste leituras com timestamp.
- Consulta do estado mais recente e histórico por período.
- Dashboard com estado atual, gráfico simples e lista de alertas.
- Regras de alerta alto/baixo com registro de abertura e reconhecimento.

Fora do MVP: comando remoto de máquina, integração direta com PLC de produção, manutenção preditiva e promessas de segurança funcional.

## Tecnologias e arquitetura

- **Dispositivo:** simulador Python primeiro; ESP32 com C++/PlatformIO depois.
- **Mensageria:** MQTT 5 com Eclipse Mosquitto; Eclipse Paho MQTT para o consumidor Python.
- **Ingestão/API:** Python + FastAPI + Pydantic; processo consumidor separado do servidor HTTP.
- **Dados:** PostgreSQL; TimescaleDB somente se escala e consultas temporais justificarem.
- **Interface:** React + TypeScript; Apache ECharts para séries temporais.
- **Observabilidade:** Prometheus/Grafana como extensão local para métricas do broker e consumidor.

## Executar a demonstração

Requer Docker Engine e Docker Compose:

```bash
docker compose up --build
```

Abra `http://localhost:8082`. O simulador publica uma leitura a cada dois segundos e ocasionalmente cruza os limites de demonstração para gerar alertas. A API fica em `http://localhost:8001`; Swagger UI em `/docs`. PostgreSQL usa a porta local `5437` e MQTT `1883`, ambos vinculados a localhost.

Para encerrar use `docker compose down`; `docker compose down -v` também apaga o banco demonstrativo.

## Endpoints implementados

```text
GET  /api/health
GET  /api/health/ready
GET  /api/equipment
GET  /api/equipment/{device_id}/latest
GET  /api/equipment/{device_id}/measurements?from=&to=&limit=
GET  /api/alerts?status=open|acknowledged|all
POST /api/alerts/{alert_id}/acknowledge
```

O consumidor valida o schema/versionamento, unidade por faixa, timezone e tamanho do payload com Pydantic; mensagens inválidas e sequências duplicadas são ignoradas sem derrubar o processo. Alertas repetidos do mesmo limite permanecem agrupados enquanto o alerta estiver aberto. O broker exige usuário e senha, e ACLs separam a leitura do consumidor, a publicação do simulador e o healthcheck.

```text
Simulador/ESP32 -> MQTT broker -> consumidor -> PostgreSQL
																			^             |
																			|             v
																FastAPI <------ dashboard
```

## Contrato de telemetria proposto

Tópico: `telemetry/{deviceId}`. Payload JSON:

```json
{
	"schemaVersion": 1,
	"deviceId": "motor-demo-01",
	"observedAt": "2026-12-15T12:00:00Z",
	"sequence": 42,
	"measurements": {
		"temperatureC": 61.4,
		"currentA": 3.2,
		"state": "running"
	}
}
```

O consumidor deve validar versão, identidade, unidade, faixa plausível, timestamp e tamanho da mensagem. Leituras inválidas são rejeitadas e contabilizadas sem derrubar o consumidor.

## Modelo persistido no MVP

- `equipment`: identificador do dispositivo, nome, localização, estado e último sinal.
- `measurements`: timestamp observado/recebido, sequência, temperatura, corrente e estado.
- `alerts`: métrica, valor, limite, estado e horários de abertura/reconhecimento.

O primeiro corte usa duas métricas fixas no contrato, sem tabela configurável de sensores; tornar sensores configuráveis fica para uma próxima etapa.

## API inicial sugerida

```text
GET  /api/equipment
GET  /api/equipment/{id}/latest
GET  /api/equipment/{id}/measurements?from=&to=&metric=
GET  /api/alerts?status=open
POST /api/alerts/{id}/acknowledge
GET  /health
```

## Plano de implementação

1. **Contrato e simulação:** definir payload e produzir leituras sintéticas reproduzíveis.
2. **Broker e ingestão:** iniciar Eclipse Mosquitto, publicar/consumir com Paho e tratar mensagens inválidas.
3. **Persistência e API:** modelar equipamento/medições, migrations e consultas por período.
4. **Alertas e interface:** regras demonstrativas, reconhecimento e gráficos.
5. **Resiliência:** autenticação de dispositivos, reconexão, duplicidade, limites de retenção e testes end-to-end.
6. **Hardware opcional:** substituir o simulador por ESP32/C++ com PlatformIO em bancada, mantendo o mesmo contrato.

## Segurança e limites

- O Compose limita a porta MQTT ao loopback e usa credenciais locais demonstrativas definidas no Compose. Configure senhas fortes por `.env` antes de qualquer ambiente compartilhado e nunca publique o broker diretamente.
- ACLs limitam `iot-simulator` a publicar em `telemetry/motor-demo-01` e `iot-consumer` a ler `telemetry/+`. TLS por dispositivo ainda não está implementado; não use fora do loopback confiável.
- Validar timestamp e sequência; considerar mensagens repetidas e fora de ordem.
- As leituras e alarmes são demonstrativos e informativos. O sistema não envia comandos, não substitui PLC, intertravamentos, alarmes certificados nem procedimentos de segurança industrial.
- Usar apenas telemetria simulada ou bancada controlada; não conectar equipamento real sem autorização e análise de risco.

## Critérios de conclusão do MVP

- O simulador publica mensagens e o consumidor persiste medições válidas.
- Uma mensagem malformada não interrompe o fluxo normal.
- A API retorna histórico ordenado e filtrado por intervalo.
- Uma leitura que viola limite abre alerta; reconhecimento não apaga o histórico.
- Compose sobe broker, banco, API e frontend para uma demonstração local.

## Status

MVP demonstrativo implementado com simulador, broker local autenticado com ACLs, consumidor, PostgreSQL, API de consulta, alertas e painel. Hardware, TLS, migrations versionadas, testes de integração e retenção configurável continuam pendentes.

## Próximos passos detalhados

### Curto prazo
1. Migrar o broker local para TLS e provisionamento seguro de credenciais por dispositivo.
2. Executar migrations versionadas em vez de confiar em criação dinâmica das tabelas.
3. Tornar sensores e limites configuráveis por equipamento, com unidade e faixa validadas.
4. Adicionar testes de integração do simulador, broker, consumidor e banco.
5. Registrar contadores de mensagens válidas, inválidas, duplicadas e fora de ordem.

### Médio prazo
1. Substituir a demo Python em bancada por ESP32/C++ com PlatformIO, preservando o contrato JSON.
2. Implementar reconexão, buffer local no dispositivo e controle explícito de qualidade de serviço MQTT.
3. Avaliar TimescaleDB para agregações temporais e retenção por faixa de idade.
4. Adicionar agregação por janela, dashboards por ativo e exportação controlada.
5. Integrar Prometheus/Grafana para broker, consumidor e API, sem expor métricas sensíveis publicamente.

### Segurança industrial
- Nunca implementar comandos de máquina neste MVP sem segregação, autorização e intertravamentos certificados.
- Validar contra procedimentos internos antes de conectar qualquer equipamento real.
- Definir retenção, recuperação de incidentes e testes de disponibilidade por ambiente.
