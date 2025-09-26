# MarineDataChat

**MarineDataChat** is an end-to-end chatbot application that allows users to query oceanographic float data using natural language. The system automatically converts user questions into SQL queries, executes them on a MySQL database, and returns insightful summaries in plain English.

## Features

- **Natural Language to SQL:** Converts user queries into database queries intelligently.
- **Schema-Aware Query Generation:** Automatically joins relevant tables (`measurements`, `FLOATS`, `TAXIS`, `ZAX`) for accurate results.
- **Error Handling & Retry:** Detects SQL errors and regenerates queries up to 5 times for robust execution.
- **Spatial and Temporal Filtering:** Supports filtering by latitude, longitude, deployment metadata, and observation dates.
- **Summarized Outputs:** Returns clear, non-technical explanations of query results.
- **Interactive Web Interface:** Built with Streamlit for easy user interaction.

## Tech Stack

- **Programming Languages:** Python
- **Frameworks & Libraries:** Streamlit, LangChain, FastEmbed, MySQL Connector, Pandas, NumPy
- **Database:** MySQL
- **Embeddings & LLMs:** FastEmbed embeddings, ChatGroq (LLM for SQL generation)

## TO run app
- **Just run:** python -m streamlit run main.py
