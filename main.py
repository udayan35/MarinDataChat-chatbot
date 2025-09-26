import streamlit as st
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
import chromadb
from langchain_community.embeddings import FastEmbedEmbeddings
import mysql.connector


# -LLM + DB CLASSES  #
class LLMHandler:
    def __init__(self, api_key, model="llama-3.1-8b-instant", temperature=0.3):
        self.llm = ChatGroq(api_key=api_key, model=model, temperature=temperature)

    def invoke(self, prompt):
        return self.llm.invoke(prompt).content.strip()


class SchemaStore:
    def __init__(self, path="./chroma_schema_store", model_name="BAAI/bge-small-en"):
        self.emb = FastEmbedEmbeddings(model_name=model_name)
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection("argo_schema")

    def populate_schema(self, documents):
        """Run once to populate schema embeddings."""
        for i, doc in enumerate(documents):
            self.collection.add(
                documents=[doc],
                ids=[f"schema_{i+1}"],
                metadatas=[{"type": "table_schema"}],
                embeddings=[self.emb.embed_query(doc)]
            )

    def get_context(self, query, n_results=3):
        query_embedding = self.emb.embed_query(query)
        results = self.collection.query(query_embeddings=[query_embedding], n_results=n_results)
        return "\n".join(results["documents"][0])


class SQLQueryGenerator:
    def __init__(self, llm_handler, schema_store):
        self.llm = llm_handler
        self.schema_store = schema_store

        self.sql_prompt = PromptTemplate(
            input_variables=["context", "question"],
            template="""
You are an expert MySQL assistant.
Use the schema below to write a SQL query that answers the question.

Schema:
{context}

Question:
{question}

Rules:
- ALWAYS use measurements as the main table.
- NEVER use staging_observations.
- Use YEAR(obs_date) for date filtering.
- Use proper JOINs with ZAX and TAXIS.

Return ONLY the SQL query without explanations.
"""
        )

    def generate(self, user_query):
        context = self.schema_store.get_context(user_query)
        prompt = self.sql_prompt.format(context=context, question=user_query)
        return self.clean_sql(self.llm.invoke(prompt))

    @staticmethod
    def clean_sql(sql):
        return sql.replace("```sql", "").replace("```", "").strip()


class DatabaseHandler:
    def __init__(self, config):
        self.config = config

    def execute_query(self, sql):
        conn = mysql.connector.connect(**self.config)
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return columns, rows


class ResultSummarizer:
    def __init__(self, llm_handler):
        self.llm = llm_handler
        self.summary_prompt = PromptTemplate(
            input_variables=["question", "columns", "rows"],
            template="""
You asked: {question}

Columns: {columns}
Sample Rows: {rows}

Write a short and clear summary in plain English for a non-technical user.
"""
        )

    def summarize(self, question, columns, rows):
        sample = rows[:10]
        prompt = self.summary_prompt.format(
            question=question, columns=columns, rows=sample
        )
        return self.llm.invoke(prompt)


class QueryOrchestrator:
    def __init__(self, llm_handler, schema_store, db_handler, summarizer):
        self.sql_generator = SQLQueryGenerator(llm_handler, schema_store)
        self.db_handler = db_handler
        self.summarizer = summarizer

    def run(self, user_query):
        sql_query = self.sql_generator.generate(user_query)
        columns, rows = self.db_handler.execute_query(sql_query)
        summary = self.summarizer.summarize(user_query, columns, rows)
        return sql_query, columns, rows, summary


#  STREAMLIT UI  #
st.set_page_config(page_title="FloatChat", page_icon="🌊", layout="centered")

st.title("🌊 FloatChat")
st.markdown(
    "<h4 style='color:#1E90FF;'>Ask anything about ocean float data!</h4>",
    unsafe_allow_html=True,
)

# Session state to store chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

if "followup_mode" not in st.session_state:
    st.session_state.followup_mode = False

# Display chat history
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.chat_message("user").markdown(msg["content"])
    else:
        st.chat_message("assistant").markdown(msg["content"])

# Initialize orchestrator
if "orchestrator" not in st.session_state:
    API_KEY = "YOUR_GROQ_API"
    DB_CONFIG = {
        "host": "localhost",
        "user": "root",
        "password": "te31357",
        "database": "AgroSIH"
    }

    schema_documents = [
        "TABLE staging_observations: TEMPORARY table for CSV loading. Columns: obs_id, depth, depth_flag, temperature, temperature_flag, salinity, salinity_flag, density, density_flag. DO NOT use this table for analytics.",
        "TABLE ZAX: z_id (PK), depth (unique), depth_flag. Join measurements.z_id = ZAX.z_id to filter by depth.",
        "TABLE TAXIS: t_id (PK), obs_date (DATE). Join measurements.t_id = TAXIS.t_id to filter by date. Use YEAR(obs_date) to filter by year.",
        "TABLE measurements: measurement_id (PK), obs_id, z_id (FK), t_id (FK), temperature, salinity, density, *_flag columns. ALWAYS use this table for analytical queries like average temperature or salinity."
    ]



    llm_handler = LLMHandler(API_KEY)
    schema_store = SchemaStore()
    schema_store.populate_schema(schema_documents)  
    db_handler = DatabaseHandler(DB_CONFIG)
    summarizer = ResultSummarizer(llm_handler)

    st.session_state.orchestrator = QueryOrchestrator(llm_handler, schema_store, db_handler, summarizer)

# Main chat input
if not st.session_state.followup_mode:
    user_input = st.chat_input("💬 Type your question about ocean data...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})

        try:
            sql, columns, rows, summary = st.session_state.orchestrator.run(user_input)

            st.session_state.messages.append(
                {"role": "assistant", "content": f"📝 **Generated SQL:**\n```sql\n{sql}\n```"}
            )
            st.session_state.messages.append(
                {"role": "assistant", "content": f"📊 **Summary:**\n{summary}"}
            )

        except Exception as e:
            st.session_state.messages.append(
                {"role": "assistant", "content": f"❌ Error while processing your query: {str(e)}"}
            )

        st.session_state.followup_mode = True
        st.rerun()

else:
    st.markdown("🤖 Would you like me to refine this query or show more details?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Yes"):
            st.session_state.messages.append(
                {"role": "assistant", "content": "🔄 Refining query... (future feature)"}
            )
            st.session_state.followup_mode = False
            st.rerun()
    with col2:
        if st.button("❌ No"):
            st.session_state.messages.append(
                {"role": "assistant", "content": "🚀 Ask me another question when you're ready!"}
            )
            st.session_state.followup_mode = False
            st.rerun()
