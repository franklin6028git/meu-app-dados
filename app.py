import streamlit as st
import pandas as pd
import io, json

st.set_page_config(page_title="Explorador de Dados", layout="wide")

@st.cache_data
def load_data(file):
    if file is None:
        return pd.read_csv("data.csv")
    data = file.read()
    # CSV
    try:
        return pd.read_csv(io.StringIO(data.decode("utf-8", errors="ignore")))
    except Exception:
        pass
    # Excel
    try:
        return pd.read_excel(io.BytesIO(data))
    except Exception:
        pass
    # JSON
    try:
        obj = json.loads(data.decode("utf-8", errors="ignore"))
        if isinstance(obj, list) and all(isinstance(x, dict) for x in obj):
            return pd.DataFrame(obj)
        elif isinstance(obj, dict):
            if all(isinstance(v, list) for v in obj.values()):
                lens = {len(v) for v in obj.values()}
                if len(lens) == 1:
                    return pd.DataFrame(obj)
            return pd.DataFrame([obj])
        else:
            return pd.DataFrame({"data": [obj]})
    except Exception:
        pass
    st.error("Não foi possível ler o arquivo enviado. Use CSV, Excel ou JSON.")
    return pd.DataFrame()

st.title("📊 Explorador de Dados Local")
st.caption("Fonte detectada: desconhecido")

uploaded = st.file_uploader("Envie outro arquivo (CSV, Excel ou JSON) para substituir os dados locais", type=["csv","xlsx","xls","json"])

df = load_data(uploaded if uploaded is not None else None)

if df.empty:
    st.warning("Sem dados para exibir.")
    st.stop()

st.subheader("Visão geral")
c1, c2, c3 = st.columns(3)
with c1:
    st.metric("Linhas", len(df))
with c2:
    st.metric("Colunas", df.shape[1])
with c3:
    st.metric("Colunas numéricas", df.select_dtypes(include="number").shape[1])

with st.expander("Tipos de dados"):
    st.write(df.dtypes.astype(str))

st.subheader("Filtros rápidos")
q = st.text_input("Busca textual (todas as colunas)")
df_filtered = df.copy()
if q:
    q_lower = q.lower()
    df_filtered = df_filtered[df_filtered.astype(str).apply(lambda row: q_lower in " ".join(row.values.astype(str)).lower(), axis=1)]

with st.expander("Filtros por coluna"):
    for col in df.columns:
        col_series = df[col]
        if pd.api.types.is_numeric_dtype(col_series):
            min_v, max_v = float(col_series.min()), float(col_series.max())
            a, b = st.slider(f"{col} (intervalo)", min_value=min_v, max_value=max_v, value=(min_v, max_v))
            df_filtered = df_filtered[(df_filtered[col].astype(float) >= a) & (df_filtered[col].astype(float) <= b)]
        elif pd.api.types.is_datetime64_any_dtype(col_series):
            min_d, max_d = pd.to_datetime(col_series).min(), pd.to_datetime(col_series).max()
            a, b = st.date_input(f"{col} (intervalo de datas)", value=(min_d, max_d))
            a = pd.to_datetime(a); b = pd.to_datetime(b)
            df_filtered = df_filtered[(pd.to_datetime(df_filtered[col]) >= a) & (pd.to_datetime(df_filtered[col]) <= b)]
        else:
            unique_vals = col_series.dropna().astype(str).unique()
            if len(unique_vals) <= 200:
                sel = st.multiselect(f"{col} (seleção múltipla)", options=sorted(unique_vals))
                if sel:
                    df_filtered = df_filtered[df_filtered[col].astype(str).isin(sel)]

st.subheader("Tabela")
st.dataframe(df_filtered, use_container_width=True)

st.subheader("Downloads")
st.download_button("Baixar dados filtrados (CSV)", data=df_filtered.to_csv(index=False).encode("utf-8"), file_name="dados_filtrados.csv", mime="text/csv")

st.markdown("---")
st.caption("App gerado automaticamente. Para personalizações (gráficos, KPIs específicos), edite o arquivo app.py.")
