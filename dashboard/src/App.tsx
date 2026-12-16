import { useCallback, useEffect, useMemo, useState } from "react";
import { Activity, AlertTriangle, Bell, Check, ChevronDown, CircleHelp, Cpu, Gauge, LayoutDashboard, Radio, RefreshCw, Settings2, Thermometer, Zap } from "lucide-react";

type Equipment = { device_id: string; name: string; location: string; state: string; last_seen: string | null };
type Measurement = { observed_at: string; sequence: number; temperature_c: number; current_a: number; state: string };
type Alert = { id: number; device_id: string; metric: string; value: number; threshold: number; status: string; opened_at: string; acknowledged_at: string | null };

function formatTime(value?: string | null) {
  return value ? new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date(value)) : "—";
}

function Sparkline({ values, color, label }: { values: number[]; color: string; label: string }) {
  const points = useMemo(() => {
    if (!values.length) return "0,48 240,48";
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;
    return values.map((value, index) => `${(index / Math.max(1, values.length - 1)) * 240},${46 - ((value - min) / range) * 38}`).join(" ");
  }, [values]);
  return <svg className="sparkline" viewBox="0 0 240 52" role="img" aria-label={label}><polyline points={points} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" /></svg>;
}

export default function App() {
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [latest, setLatest] = useState<Measurement | null>(null);
  const [history, setHistory] = useState<Measurement[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [apiStatus, setApiStatus] = useState("Connecting");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadEquipment = useCallback(async () => {
    const response = await fetch("/api/equipment");
    if (!response.ok) throw new Error("Could not load equipment");
    const data = await response.json() as Equipment[];
    setEquipment(data);
    setSelectedId((current) => current || data[0]?.device_id || "");
  }, []);

  const loadDevice = useCallback(async (deviceId: string) => {
    if (!deviceId) return;
    const [latestResponse, historyResponse, alertsResponse] = await Promise.all([
      fetch(`/api/equipment/${encodeURIComponent(deviceId)}/latest`),
      fetch(`/api/equipment/${encodeURIComponent(deviceId)}/measurements?limit=80`),
      fetch(`/api/alerts?status=open`),
    ]);
    if (latestResponse.ok) setLatest(await latestResponse.json() as Measurement);
    else if (latestResponse.status === 404) setLatest(null);
    else throw new Error("Could not load latest telemetry");
    if (!historyResponse.ok || !alertsResponse.ok) throw new Error("Could not load monitoring data");
    const points = await historyResponse.json() as Measurement[];
    setHistory(points.reverse());
    setAlerts((await alertsResponse.json() as Alert[]).filter((alert) => alert.device_id === deviceId));
  }, []);

  const refresh = useCallback(async () => {
    setBusy(true);
    try {
      await loadEquipment();
      if (selectedId) await loadDevice(selectedId);
      setApiStatus("Live");
      setError("");
    } catch (cause) {
      setApiStatus("Offline");
      setError(cause instanceof Error ? cause.message : "Unable to reach the monitoring API");
    } finally {
      setBusy(false);
    }
  }, [loadDevice, loadEquipment, selectedId]);

  useEffect(() => { void refresh(); }, [refresh]);
  useEffect(() => {
    if (!selectedId) return;
    void loadDevice(selectedId).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : "Request failed"));
  }, [selectedId, loadDevice]);
  useEffect(() => {
    const timer = window.setInterval(() => { void refresh(); }, 5000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  async function acknowledge(alertId: number) {
    const response = await fetch(`/api/alerts/${alertId}/acknowledge`, { method: "POST" });
    if (!response.ok) { setError("Could not acknowledge alert"); return; }
    await loadDevice(selectedId);
  }

  const temperatures = history.map((point) => point.temperature_c);
  const currents = history.map((point) => point.current_a);
  const state = latest?.state ?? equipment.find((item) => item.device_id === selectedId)?.state ?? "unknown";

  return (
    <div className="dashboard-shell">
      <aside className="sidebar">
        <a className="brand" href="#home"><span className="brand-symbol"><Activity size={18} /></span><span>sentinel<span className="brand-dot">.</span><small>INDUSTRIAL MONITORING</small></span></a>
        <div className="side-section-label">MONITORAMENTO</div>
        <a className="nav-item active" href="#overview"><LayoutDashboard size={17} /> Visão geral</a>
        <a className="nav-item" href="#equipamentos"><Cpu size={17} /> Equipamentos <span>{equipment.length}</span></a>
        <a className="nav-item" href="#alertas"><Bell size={17} /> Alertas <span className="alert-count">{alerts.length}</span></a>
        <div className="side-section-label side-section-lower">SISTEMA</div>
        <a className="nav-item" href="#config"><Settings2 size={17} /> Configurações</a>
        <a className="nav-item" href="#ajuda"><CircleHelp size={17} /> Documentação</a>
        <div className="sidebar-bottom"><div className="demo-chip"><span /> AMBIENTE DEMONSTRATIVO</div><div className="user-card"><div className="user-avatar">IO</div><div><b>IoT Operator</b><small>Demo workspace</small></div><ChevronDown size={15} /></div></div>
      </aside>

      <main className="main-area">
        <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>Monitoramento</b></div><div className="top-actions"><div className={`connection ${apiStatus.toLowerCase()}`}><i /> {apiStatus}</div><button className="top-icon" aria-label="Notificações"><Bell size={17} /></button><div className="top-avatar">IO</div></div></header>
        <section className="page-heading"><div><div className="eyebrow"><Radio size={13} /> LIVE TELEMETRY</div><h1>Monitoramento <em>industrial</em></h1><p>Visibilidade em tempo real dos equipamentos conectados.</p></div><div className="heading-controls"><label className="device-picker"><Cpu size={16} /><select id="device" value={selectedId} onChange={(event) => setSelectedId(event.target.value)} aria-label="Selecionar equipamento">{equipment.length ? equipment.map((item) => <option value={item.device_id} key={item.device_id}>{item.name}</option>) : <option value="">Nenhum equipamento</option>}</select><ChevronDown size={14} /></label><button className="refresh-button" onClick={() => void refresh()} disabled={busy}><RefreshCw size={15} className={busy ? "spin" : ""} /> Atualizar</button></div></section>
        {error && <div className="error-banner"><AlertTriangle size={16} /> {error}</div>}
        <div className="demo-warning"><AlertTriangle size={15} /><span><b>Dados demonstrativos.</b> Este painel é somente leitura e não controla máquinas nem substitui sistemas de segurança industrial.</span></div>
        <section className="metric-grid" id="overview">
          <article className="metric-card"><div className="metric-top"><span>Temperatura</span><span className="metric-icon temp"><Thermometer size={17} /></span></div><div className="metric-value">{latest ? latest.temperature_c.toFixed(1) : "—"}<small>°C</small></div><Sparkline values={temperatures} color="#64d6bb" label="Histórico de temperatura"/><div className="metric-foot"><span className="live-dot" /> LIMITE DEMO 75°C <span className="metric-latest">{formatTime(latest?.observed_at)}</span></div></article>
          <article className="metric-card"><div className="metric-top"><span>Corrente elétrica</span><span className="metric-icon current"><Zap size={17} /></span></div><div className="metric-value">{latest ? latest.current_a.toFixed(2) : "—"}<small>A</small></div><Sparkline values={currents} color="#f6bf66" label="Histórico de corrente"/><div className="metric-foot"><span className="live-dot amber" /> LIMITE DEMO 8A <span className="metric-latest">{formatTime(latest?.observed_at)}</span></div></article>
          <article className="metric-card state-card"><div className="metric-top"><span>Estado operacional</span><span className="metric-icon state"><Gauge size={17} /></span></div><div className="state-value"><span className={`state-indicator ${state}`} />{state === "unknown" ? "Sem dados" : state === "running" ? "Em operação" : state === "stopped" ? "Parado" : state === "idle" ? "Ocioso" : "Falha"}</div><div className="state-equipment">{equipment.find((item) => item.device_id === selectedId)?.location ?? "Aguardando equipamento"}</div><div className="metric-foot"><span className="live-dot" /> ÚLTIMO SINAL {formatTime(equipment.find((item) => item.device_id === selectedId)?.last_seen)}</div></article>
        </section>

        <section className="content-grid"><article className="panel history-panel"><div className="panel-heading"><div><h2>Histórico de telemetria</h2><p>Últimas leituras recebidas do equipamento</p></div><span className="period-pill">ÚLTIMAS 80</span></div><div className="history-table-wrap"><table><thead><tr><th>HORÁRIO</th><th>TEMPERATURA</th><th>CORRENTE</th><th>ESTADO</th><th>SEQ.</th></tr></thead><tbody>{history.slice(-12).reverse().map((point) => <tr key={`${point.sequence}-${point.observed_at}`}><td>{formatTime(point.observed_at)}</td><td>{point.temperature_c.toFixed(1)} °C</td><td>{point.current_a.toFixed(2)} A</td><td><span className="table-state"><i />{point.state}</span></td><td className="sequence">#{point.sequence}</td></tr>)}</tbody></table>{history.length === 0 && <div className="empty">Aguardando telemetria do simulador…</div>}</div><div className="panel-foot"><span><span className="live-dot" /> Atualização automática a cada 5 segundos</span><span>{history.length} leituras carregadas</span></div></article>
          <article className="panel alerts-panel" id="alertas"><div className="panel-heading"><div><h2>Alertas abertos</h2><p>Limites demonstrativos excedidos</p></div><span className="alert-badge">{alerts.length}</span></div><div className="alert-list">{alerts.map((alert) => <div className="alert-row" key={alert.id}><div className="alert-symbol"><AlertTriangle size={16} /></div><div className="alert-copy"><b>{alert.metric === "temperatureC" ? "Temperatura elevada" : "Corrente elevada"}</b><span>{alert.value.toFixed(1)} · limite {alert.threshold} · {formatTime(alert.opened_at)}</span></div><button aria-label="Reconhecer alerta" title="Reconhecer alerta" onClick={() => void acknowledge(alert.id)}><Check size={15} /></button></div>)}{alerts.length === 0 && <div className="empty alert-empty"><span className="ok-symbol"><Check size={17} /></span><b>Nenhum alerta aberto</b><span>Os limites estão dentro da faixa demonstrativa.</span></div>}</div><div className="alert-footer"><AlertTriangle size={13} /> Alertas requerem avaliação humana.</div></article></section>
        <footer className="main-footer"><span>SENTINEL IOT <span>·</span> PROTÓTIPO DE PORTFÓLIO</span><span>Broker MQTT <b>·</b> PostgreSQL <b>·</b> FastAPI</span></footer>
      </main>
    </div>
  );
}
