import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv
import pandas as pd
from collections import Counter
import plotly.graph_objects as go

# Load API Key
# You can store the key in a .env file as GOOGLE_API_KEY or
# hardcode a default here.  The value supplied by the user will
# be used if the environment variable is not set.
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY", "AIzaSyBcsXQisnNp8kcaHrRwtzbjIqWVI-4xB_8")

# configure the Generative AI client
genai.configure(api_key=api_key)

# Determine which model to use.  The workspace user reported a
# "models/gemini-pro is not found" error, so we list available
# models and pick a valid one.  This also helps during development.
#
# NOTE: you can override MODEL_NAME via an environment variable if
# you'd like to force a particular model.

# list_models returns an iterable generator; convert to list first
available_models = list(genai.list_models())
model_names = [m.name for m in available_models]

# choose the model to instantiate
preferred = os.getenv("MODEL_NAME", "gemini-2.5 flash")
if preferred not in model_names:
    # fallback logic - pick first model that supports generate_content
    preferred = model_names[0]

model = genai.GenerativeModel(preferred)

# Initialize session state
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
if "question_counter" not in st.session_state:
    st.session_state.question_counter = 0
if "categories_used" not in st.session_state:
    st.session_state.categories_used = []

# Sidebar configuration
st.sidebar.title("⚙️ Settings")

# Category selector
sports_categories = [
    "All Sports",
    "Cricket",
    "Football/Soccer",
    "Basketball",
    "Tennis",
    "Baseball",
    "Hockey",
    "Rugby",
    "Volleyball",
    "Golf",
]
selected_category = st.sidebar.selectbox("Select Sport Category:", sports_categories)

# Temperature slider for creativity
temperature = st.sidebar.slider(
    "Response Creativity (Temperature):",
    min_value=0.0,
    max_value=1.0,
    value=0.7,
    step=0.1,
    help="Lower = more focused, Higher = more creative"
)

# Divider
st.sidebar.divider()

# Statistics section in sidebar
st.sidebar.subheader("📊 Statistics")
st.sidebar.metric("Total Questions Asked", st.session_state.question_counter)
if st.session_state.categories_used:
    most_common = Counter(st.session_state.categories_used).most_common(1)[0][0]
    st.sidebar.metric("Most Asked Category", most_common)

# History button
if st.sidebar.button("🗑️ Clear History"):
    st.session_state.conversation_history = []
    st.session_state.question_counter = 0
    st.session_state.categories_used = []
    st.rerun()

st.title("🏆 Sports AI Chatbot")
st.write(f"Ask me anything about **{selected_category}**!")

# Main content area
user_input = st.text_input("Ask a sports question:")

def get_response(question, category, temp):
    category_prompt = f"Focus on {category} specifically." if category != "All Sports" else ""
    
    prompt = f"""
    You are a sports expert chatbot.

    Only answer sports related questions such as:
    cricket, football, basketball, tennis, players, tournaments.

    {category_prompt}

    If the question is not about sports reply:
    'I only answer sports related questions.'

    Question: {question}
    """

    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=temp,
        )
    )

    return response.text


if st.button("Ask", type="primary"):
    if user_input:
        st.session_state.question_counter += 1
        st.session_state.categories_used.append(selected_category)
        
        answer = get_response(user_input, selected_category, temperature)
        
        # Add to conversation history
        st.session_state.conversation_history.append({
            "question": user_input,
            "answer": answer,
            "category": selected_category
        })
        
        st.rerun()

# Display current response
if st.session_state.conversation_history:
    latest = st.session_state.conversation_history[-1]
    
    st.divider()
    st.subheader("🤖 Latest Response")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"**Q:** {latest['question']}")
    with col2:
        st.caption(f"Category: {latest['category']}")
    
    st.markdown(f"**A:** {latest['answer']}")

# Display conversation history
if len(st.session_state.conversation_history) > 0:
    st.divider()
    st.subheader("📝 Conversation History")
    
    with st.expander(f"View {len(st.session_state.conversation_history)} past question(s)"):
        for idx, item in enumerate(st.session_state.conversation_history[:-1], 1):
            st.markdown(f"**Q{idx}:** {item['question']}")
            st.markdown(f"*A{idx}:* {item['answer'][:200]}...")
            st.caption(f"Category: {item['category']}")
            st.divider()

# Show statistics chart
if st.session_state.categories_used:
    st.divider()
    st.subheader("📈 Category Distribution")
    
    category_counts = Counter(st.session_state.categories_used)
    
    fig = go.Figure(
        data=[
            go.Bar(
                x=list(category_counts.keys()),
                y=list(category_counts.values()),
                marker_color="#1f77b4"
            )
        ]
    )
    fig.update_layout(
        title="Questions by Sport Category",
        xaxis_title="Sport Category",
        yaxis_title="Number of Questions",
        height=400,
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)
