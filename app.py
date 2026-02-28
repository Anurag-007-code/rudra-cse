import io
import json
import os
import random
import re
import sqlite3
import smtplib
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

import requests
from dotenv import load_dotenv
from flask import (
    Flask,
    Response,
    abort,
    g,
    jsonify,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
)
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

load_dotenv()


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "learnsphere.db")
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".webm", ".ogg", ".mp4"}
MAX_AUDIO_BYTES = int(os.getenv("MAX_AUDIO_BYTES", str(10 * 1024 * 1024)))
TRUSTED_SOURCE_DOMAINS = {
    "wikipedia.org",
    "arxiv.org",
    "scikit-learn.org",
    "pytorch.org",
    "tensorflow.org",
    "docs.python.org",
    "openai.com",
    "stanford.edu",
    "mit.edu",
    "nature.com",
}
CURRICULUM_BY_LEVEL: Dict[str, List[Dict[str, Any]]] = {
    "beginner": [
        {
            "num": "I",
            "title": "Python and Math Foundations",
            "topics": [
                "Python Basics and Syntax",
                "Data Types, Loops, and Functions",
                "NumPy Arrays and Vectorized Operations",
                "Pandas DataFrames and Data Cleaning",
                "Linear Algebra for ML",
                "Probability Distributions and Sampling",
                "Statistics for Data Analysis",
                "Data Visualization with Matplotlib and Seaborn",
            ],
        },
        {
            "num": "II",
            "title": "Core Machine Learning Concepts",
            "topics": [
                "What is Machine Learning?",
                "Supervised, Unsupervised, and Reinforcement Learning",
                "Features, Labels, and Training Data",
                "Train, Validation, and Test Splits",
                "Bias-Variance Tradeoff",
                "Overfitting and Underfitting",
                "Loss Functions and Optimization Intuition",
                "Evaluation Metrics Basics",
            ],
        },
        {
            "num": "III",
            "title": "First Classical Algorithms",
            "topics": [
                "Linear Regression",
                "Logistic Regression",
                "K-Nearest Neighbors",
                "Naive Bayes",
                "Decision Trees",
                "Random Forest Basics",
                "Support Vector Machine Intuition",
                "K-Means Clustering",
            ],
        },
        {
            "num": "IV",
            "title": "Data Preparation and Feature Work",
            "topics": [
                "Missing Values and Imputation",
                "Categorical Encoding",
                "Feature Scaling and Normalization",
                "Outlier Detection Basics",
                "Feature Selection Methods",
                "Feature Engineering Patterns",
                "Pipelines in scikit-learn",
                "Data Leakage Prevention",
            ],
        },
        {
            "num": "V",
            "title": "Model Evaluation and Tuning",
            "topics": [
                "Confusion Matrix and Classification Metrics",
                "Precision, Recall, and F1 Score",
                "ROC Curve and AUC",
                "Cross Validation in Practice",
                "Hyperparameter Search (Grid and Random)",
                "Learning Curves",
                "Error Analysis Workflow",
                "Model Interpretation Basics",
            ],
        },
        {
            "num": "VI",
            "title": "Beginner Projects and Deployment",
            "topics": [
                "House Price Prediction Project",
                "Customer Churn Prediction Project",
                "Iris Classification Project",
                "Titanic End-to-End Workflow",
                "Model Serialization with Pickle and Joblib",
                "Building a Simple Inference API",
                "Monitoring Basic Model Performance",
                "Beginner Capstone Project",
            ],
        },
    ],
    "intermediate": [
        {
            "num": "I",
            "title": "Advanced Classical Machine Learning",
            "topics": [
                "Support Vector Machines in Depth",
                "Tree Ensembles and Random Forest Optimization",
                "Gradient Boosting with XGBoost",
                "LightGBM and CatBoost",
                "Advanced Clustering (DBSCAN and Hierarchical)",
                "Gaussian Mixture Models",
                "Dimensionality Reduction with PCA",
                "Feature Interaction Modeling",
            ],
        },
        {
            "num": "II",
            "title": "Neural Network Fundamentals",
            "topics": [
                "Perceptrons and Multilayer Networks",
                "Activation Functions and Their Tradeoffs",
                "Forward Pass and Computational Graphs",
                "Backpropagation Derivation",
                "Weight Initialization Strategies",
                "Regularization (L1, L2, Dropout)",
                "Batch Normalization",
                "Optimization Algorithms (SGD, Momentum, Adam)",
            ],
        },
        {
            "num": "III",
            "title": "Computer Vision",
            "topics": [
                "Convolutional Neural Networks",
                "Pooling, Stride, and Receptive Fields",
                "Transfer Learning with Pretrained Models",
                "Data Augmentation for Vision",
                "Object Detection Fundamentals",
                "Image Segmentation Basics",
                "Vision Model Evaluation",
                "Vision Project: Image Classification Pipeline",
            ],
        },
        {
            "num": "IV",
            "title": "Natural Language Processing",
            "topics": [
                "Text Preprocessing and Tokenization",
                "Bag of Words and TF-IDF",
                "Word Embeddings (Word2Vec, GloVe)",
                "Recurrent Neural Networks and LSTM",
                "Attention Mechanism Basics",
                "Text Classification Pipeline",
                "Named Entity Recognition Basics",
                "NLP Project: Sentiment Analysis",
            ],
        },
        {
            "num": "V",
            "title": "Time Series and Recommendation",
            "topics": [
                "Time Series Decomposition",
                "ARIMA and SARIMA",
                "Feature-Based Forecasting",
                "Sequence Models for Forecasting",
                "Collaborative Filtering",
                "Matrix Factorization for Recommenders",
                "Ranking Metrics for Recommenders",
                "Project: Demand Forecasting System",
            ],
        },
        {
            "num": "VI",
            "title": "Intermediate MLOps and Reliability",
            "topics": [
                "Experiment Tracking",
                "Model Versioning",
                "Data Validation and Schema Checks",
                "Offline and Online Evaluation",
                "A/B Testing for Models",
                "Drift Detection and Alerting",
                "Serving Models with FastAPI",
                "Intermediate End-to-End Capstone",
            ],
        },
    ],
    "advanced": [
        {
            "num": "I",
            "title": "Transformers and Attention at Scale",
            "topics": [
                "Self-Attention from First Principles",
                "Multi-Head Attention Internals",
                "Positional Encodings and Variants",
                "Encoder-Decoder Transformer Architecture",
                "Decoder-Only LLM Architectures",
                "Efficient Attention Mechanisms",
                "Transformer Scaling Laws",
                "Vision and Multimodal Transformers",
            ],
        },
        {
            "num": "II",
            "title": "Modern Generative Modeling",
            "topics": [
                "Variational Autoencoders in Depth",
                "GAN Objectives and Stabilization",
                "Normalizing Flows",
                "Diffusion Models Theory",
                "Latent Diffusion Systems",
                "Autoregressive Image Generation",
                "Evaluation of Generative Models",
                "Generative Model Fine-Tuning",
            ],
        },
        {
            "num": "III",
            "title": "Optimization and Training Theory",
            "topics": [
                "Second-Order Optimization Methods",
                "Adaptive Optimizers (AdamW, LAMB, Adafactor)",
                "Learning Rate Scheduling Strategies",
                "Loss Landscape Analysis",
                "Sharpness-Aware Minimization",
                "Neural Tangent Kernel Intuition",
                "Generalization in Deep Networks",
                "Large-Batch Training Dynamics",
            ],
        },
        {
            "num": "IV",
            "title": "RL, Sequence Decision, and Agents",
            "topics": [
                "Markov Decision Processes",
                "Policy Gradient Methods",
                "Actor-Critic Algorithms",
                "Offline Reinforcement Learning",
                "Model-Based Reinforcement Learning",
                "RLHF and Preference Optimization",
                "Tool-Using AI Agents",
                "Multi-Agent Coordination",
            ],
        },
        {
            "num": "V",
            "title": "Production ML and Systems",
            "topics": [
                "Distributed Training (DDP and ZeRO)",
                "Model Parallelism and Pipeline Parallelism",
                "Quantization, Pruning, and Distillation",
                "Inference Optimization and Caching",
                "Serving LLMs in Production",
                "Observability for ML Systems",
                "Safety Guardrails and Red Teaming",
                "Cost and Latency Optimization",
            ],
        },
        {
            "num": "VI",
            "title": "Research and Applied Advanced Projects",
            "topics": [
                "Reading ML Research Papers Efficiently",
                "Reproducing a Published Result",
                "Designing Reliable Evaluation Protocols",
                "Ablation Studies and Error Taxonomy",
                "Advanced Vision Project",
                "Advanced NLP Project",
                "Advanced Recommendation Project",
                "Research-Grade Capstone",
            ],
        },
    ],
}

LEVEL_TOPIC_TOTAL = {
    level: sum(len(phase["topics"]) for phase in phases) for level, phases in CURRICULUM_BY_LEVEL.items()
}


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean_text(value: Any, max_len: int = 4000) -> str:
    if value is None:
        return ""
    text = str(value).replace("\x00", " ").strip()
    text = " ".join(text.split())
    return text[:max_len]


def estimate_tokens(text: str) -> int:
    # Cheap approximation good enough for UI status.
    return max(1, int(len(text) / 4))


def make_http_session() -> requests.Session:
    retry = Retry(
        total=2,
        read=2,
        connect=2,
        status=2,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET", "POST"]),
    )
    adapter = HTTPAdapter(max_retries=retry)
    s = requests.Session()
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


HTTP = make_http_session()


class ProviderError(Exception):
    pass


class AIProviderManager:
    def __init__(self) -> None:
        self.openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_chat_model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
        self.openai_transcribe_model = os.getenv("OPENAI_TRANSCRIBE_MODEL", "whisper-1")
        self.openai_tts_model = os.getenv("OPENAI_TTS_MODEL", "tts-1")
        self.openai_tts_voice = os.getenv("OPENAI_TTS_VOICE", "alloy")

        self.enable_ollama = os.getenv("ENABLE_OLLAMA", "0") == "1"
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1")
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

    def _openai_headers(self) -> Dict[str, str]:
        if not self.openai_key:
            raise ProviderError("OPENAI_API_KEY is not set.")
        return {"Authorization": f"Bearer {self.openai_key}"}

    def chat(
        self,
        user_message: str,
        history: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        history = history or []
        tutor_prompt = (
            "You are LearnSphere AI Tutor, a practical machine-learning mentor. "
            "Help learners across beginner, intermediate, and advanced levels. "
            "Give accurate, structured explanations. Use short sections and bullet steps when useful. "
            "When asked for code, provide runnable Python and briefly explain key lines. "
            "When user context is unclear, ask one clarifying question before going deep. "
            "Avoid unsafe or harmful instructions."
        )
        active_system_prompt = clean_text(system_prompt or tutor_prompt, max_len=4000)

        messages: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": active_system_prompt,
            }
        ]
        for item in history[-8:]:
            role = item.get("role", "").strip()
            content = clean_text(item.get("content", ""), max_len=3000)
            if role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})

        try:
            return self._chat_openai(messages)
        except Exception as primary_error:
            if self.enable_ollama:
                try:
                    return self._chat_ollama(messages)
                except Exception as fallback_error:
                    raise ProviderError(
                        f"Primary provider failed ({primary_error}); fallback failed ({fallback_error})."
                    ) from fallback_error
            raise ProviderError(f"Chat provider failed: {primary_error}") from primary_error

    def _chat_openai(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {"model": self.openai_chat_model, "messages": messages, "temperature": 0.4}
        resp = HTTP.post(url, headers=self._openai_headers(), json=payload, timeout=(5, 45))
        if resp.status_code >= 400:
            raise ProviderError(f"OpenAI chat error {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        answer = data["choices"][0]["message"]["content"].strip()
        return {
            "answer": answer,
            "model_used": data.get("model", self.openai_chat_model),
            "provider": "openai",
            "usage": data.get("usage", {}),
        }

    def _chat_ollama(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = f"{self.ollama_host}/api/chat"
        payload = {"model": self.ollama_model, "messages": messages, "stream": False}
        resp = HTTP.post(url, json=payload, timeout=(5, 60))
        if resp.status_code >= 400:
            raise ProviderError(f"Ollama chat error {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        answer = data.get("message", {}).get("content", "").strip()
        if not answer:
            raise ProviderError("Ollama returned an empty response.")
        return {"answer": answer, "model_used": self.ollama_model, "provider": "ollama", "usage": {}}

    def transcribe(self, filename: str, content: bytes) -> Dict[str, Any]:
        if not self.openai_key:
            raise ProviderError("Transcription requires OPENAI_API_KEY.")
        url = "https://api.openai.com/v1/audio/transcriptions"
        files = {"file": (filename, content)}
        data = {"model": self.openai_transcribe_model}
        resp = HTTP.post(url, headers=self._openai_headers(), files=files, data=data, timeout=(8, 90))
        if resp.status_code >= 400:
            raise ProviderError(f"OpenAI transcription error {resp.status_code}: {resp.text[:400]}")
        payload = resp.json()
        text = clean_text(payload.get("text", ""), max_len=8000)
        return {
            "text": text,
            "model_used": self.openai_transcribe_model,
            "provider": "openai",
        }

    def tts(self, text: str) -> Tuple[bytes, Dict[str, Any]]:
        if not self.openai_key:
            raise ProviderError("Text-to-speech requires OPENAI_API_KEY.")
        url = "https://api.openai.com/v1/audio/speech"
        payload = {"model": self.openai_tts_model, "voice": self.openai_tts_voice, "input": text}
        resp = HTTP.post(url, headers=self._openai_headers(), json=payload, timeout=(8, 90))
        if resp.status_code >= 400:
            raise ProviderError(f"OpenAI TTS error {resp.status_code}: {resp.text[:400]}")
        return resp.content, {"model_used": self.openai_tts_model, "provider": "openai"}

    def mindmap(self, topic: str) -> Dict[str, Any]:
        prompt = (
            "Create a compact learning mind map as JSON with this exact schema: "
            '{"title":"string","children":[{"title":"string","children":[...]}]}. '
            "Rules: max depth 3, max 5 children per node, concise titles only."
        )
        messages = [{"role": "system", "content": prompt}, {"role": "user", "content": topic}]

        try:
            result = self._mindmap_openai(messages)
        except Exception as primary_error:
            if self.enable_ollama:
                try:
                    result = self._mindmap_ollama(messages)
                except Exception as fallback_error:
                    raise ProviderError(
                        f"Mind map provider failed. Primary: {primary_error}; fallback: {fallback_error}"
                    ) from fallback_error
            else:
                raise ProviderError(f"Mind map generation failed: {primary_error}") from primary_error

        mermaid = to_mermaid_mindmap(result["tree"])
        result["mermaid"] = mermaid
        return result

    def _mindmap_openai(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.openai_chat_model,
            "messages": messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        resp = HTTP.post(url, headers=self._openai_headers(), json=payload, timeout=(5, 60))
        if resp.status_code >= 400:
            raise ProviderError(f"OpenAI mind map error {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        raw = data["choices"][0]["message"]["content"]
        parsed = json.loads(raw)
        tree = normalize_tree(parsed)
        return {
            "tree": tree,
            "model_used": data.get("model", self.openai_chat_model),
            "provider": "openai",
            "usage": data.get("usage", {}),
        }

    def _mindmap_ollama(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = f"{self.ollama_host}/api/chat"
        payload = {"model": self.ollama_model, "messages": messages, "stream": False}
        resp = HTTP.post(url, json=payload, timeout=(5, 90))
        if resp.status_code >= 400:
            raise ProviderError(f"Ollama mind map error {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        content = data.get("message", {}).get("content", "").strip()
        if not content:
            raise ProviderError("Ollama returned empty mind map content.")
        # Try direct JSON first; if wrapped in markdown, extract braces.
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            start, end = content.find("{"), content.rfind("}")
            if start == -1 or end == -1 or start >= end:
                raise ProviderError("Failed to parse mind map JSON from Ollama output.")
            parsed = json.loads(content[start : end + 1])
        tree = normalize_tree(parsed)
        return {"tree": tree, "model_used": self.ollama_model, "provider": "ollama", "usage": {}}


PROVIDERS = AIProviderManager()


def normalize_tree(raw: Dict[str, Any], depth: int = 0, max_depth: int = 3) -> Dict[str, Any]:
    title = clean_text(raw.get("title", "Topic"), max_len=120)
    node = {"title": title, "children": []}
    if depth >= max_depth:
        return node
    children = raw.get("children") or []
    if not isinstance(children, list):
        children = []
    for child in children[:5]:
        if isinstance(child, dict):
            node["children"].append(normalize_tree(child, depth=depth + 1, max_depth=max_depth))
    return node


def to_mermaid_mindmap(tree: Dict[str, Any]) -> str:
    lines = ["mindmap", "  root((%s))" % tree["title"]]

    def walk(node: Dict[str, Any], level: int) -> None:
        for child in node.get("children", []):
            indent = "  " + "  " * level
            lines.append(f"{indent}{child['title']}")
            walk(child, level + 1)

    walk(tree, 1)
    return "\n".join(lines)


def ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def infer_topic_from_text(text: str) -> str:
    cleaned = clean_text(text, max_len=120)
    if not cleaned:
        return "Machine Learning"
    candidates = [
        "gradient descent",
        "neural network",
        "data preprocessing",
        "overfitting",
        "feature engineering",
        "classification",
        "regression",
        "transformer",
        "attention",
        "random forest",
        "logistic regression",
        "linear regression",
    ]
    low = cleaned.lower()
    for c in candidates:
        if c in low:
            return c.title()
    return cleaned.split("?")[0][:80]


def local_topic_explanation(topic: str, explanation_type: str, level: str, sources: List[Dict[str, str]]) -> str:
    base = topic or "Machine Learning"
    lvl = (level or "intermediate").title()
    snippets = [s.get("snippet", "") for s in sources if s.get("snippet")]
    snippet_text = snippets[0] if snippets else ""
    if explanation_type == "code":
        return (
            f"{base} - {lvl} runnable Python example:\n\n"
            "```python\n"
            "import numpy as np\n\n"
            "def train_step(X, y, w, b, lr=0.01):\n"
            "    y_pred = X @ w + b\n"
            "    error = y_pred - y\n"
            "    dw = (X.T @ error) / len(X)\n"
            "    db = float(error.mean())\n"
            "    w = w - lr * dw\n"
            "    b = b - lr * db\n"
            "    loss = float((error ** 2).mean())\n"
            "    return w, b, loss\n"
            "```\n\n"
            f"How to adapt for {base}: replace `X, y` with your dataset and tune `lr`."
        )
    if explanation_type == "visual":
        return (
            f"{base} - {lvl} animated diagram script:\n"
            "1. Scene A: show raw input data entering the pipeline.\n"
            "2. Scene B: highlight the transformation step with arrows and labels.\n"
            "3. Scene C: show model output and error signal.\n"
            "4. Scene D: animate feedback loop updating the model.\n"
            "5. Scene E: compare before-vs-after performance bars.\n\n"
            f"Caption: {snippet_text or 'Use simple shapes and color-code data flow to build intuition.'}"
        )
    if explanation_type == "audio":
        return (
            f"Narrated lesson script for {base} ({lvl}):\n\n"
            "Welcome. In this lesson, we will build intuition first, then mechanics.\n"
            f"{base} helps a model improve by learning patterns from data.\n"
            "Focus on three things: what goes in, what the model changes, and how we measure improvement.\n"
            "When performance is weak, we inspect features, data quality, and training settings.\n"
            "By iterating in small steps, we move from unstable results to reliable outcomes.\n"
            "Pause and reflect: what one change would improve your current pipeline today?"
        )
    return (
        f"{base} ({lvl}) - written explanation:\n"
        "This topic sits in the model-improvement loop: prepare data, train, evaluate, and refine.\n"
        "Key checkpoints:\n"
        "1. Inputs are clean, normalized, and representative.\n"
        "2. Training objective matches business goal.\n"
        "3. Validation shows stable improvement.\n"
        "4. Errors are analyzed by segment, not only overall score.\n"
        "5. Changes are tracked so improvements are reproducible.\n\n"
        f"Trusted context: {snippet_text or 'Use credible docs and peer-reviewed references for implementation details.'}"
    )


def fallback_chat_answer(message: str) -> str:
    text = clean_text(message, max_len=800)
    topic = infer_topic_from_text(text)
    return (
        f"{topic} - clear explanation\n\n"
        "What it is:\n"
        f"{topic} is part of the ML workflow that improves model quality through data, training, and evaluation decisions.\n\n"
        "How to apply it in practice:\n"
        "1. Start with a measurable target metric.\n"
        "2. Build a baseline pipeline end-to-end.\n"
        "3. Change one variable at a time and compare validation results.\n"
        "4. Track failure cases and fix highest-impact errors first.\n"
        "5. Keep only reproducible improvements before deployment.\n\n"
        "Common mistakes:\n"
        "- Optimizing training score without validation checks.\n"
        "- Changing multiple parameters at once.\n"
        "- Ignoring data quality and leakage.\n\n"
        "Quick next step:\n"
        f"Run one controlled experiment today for: {text or topic}"
    )


def local_quiz(topic: str, num_questions: int = 5) -> List[Dict[str, Any]]:
    t = clean_text(topic, max_len=120) or "Machine Learning"
    templates = [
        (
            f"What is the primary goal of {t} in an ML pipeline?",
            ["Reduce random noise only", "Improve model performance reliably", "Increase dataset size automatically", "Remove all features"],
            1,
            f"{t} should make model outcomes more reliable and measurable, not just change data size or complexity."
        ),
        (
            f"When working on {t}, what should you validate first?",
            ["GPU temperature", "Training runtime only", "Metric improvement on validation data", "Number of code files"],
            2,
            "Validation metrics are the first signal that a change actually helps generalization."
        ),
        (
            "Which workflow is best practice for model improvement?",
            ["Tune everything at once", "One change at a time with tracking", "Skip baseline and deploy fast", "Rely on training loss only"],
            1,
            "Controlled iteration is the fastest way to identify what truly works."
        ),
        (
            "What is a strong sign of data leakage?",
            ["Validation score much lower than training score", "Unusually perfect validation score unexpectedly", "Model trains slowly", "Features are normalized"],
            1,
            "Suspiciously high validation performance can indicate leakage from target or future information."
        ),
        (
            f"For {t}, which result should trigger a rollback?",
            ["Small training gain but validation drop", "Stable validation and lower latency", "Equivalent quality with lower cost", "Cleaner feature pipeline"],
            0,
            "If validation quality drops, the change hurts real performance even if training looks better."
        ),
    ]
    out = []
    for q, opts, ans, exp in templates[: max(1, min(10, num_questions))]:
        out.append({"question": q, "options": opts, "answer_index": ans, "explanation": exp})
    return out


def fallback_mindmap(topic: str) -> Dict[str, Any]:
    t = clean_text(topic, max_len=80) or "Machine Learning"
    k = t.lower()

    def node(title: str, children: List[str]) -> Dict[str, Any]:
        return {"title": title, "children": [{"title": c} for c in children]}

    if "gradient descent" in k:
        return {
            "title": t,
            "children": [
                node("Intuition", ["Downhill search", "Loss landscape", "Step size"]),
                node("Key Components", ["Parameters", "Learning Rate", "Gradient"]),
                node("Variants", ["Batch GD", "Mini-batch GD", "Stochastic GD"]),
                node("Common Issues", ["Overshooting", "Slow convergence", "Local minima"]),
                node("Practical Tips", ["Normalize features", "Tune lr", "Use early stopping"]),
            ],
        }
    if "neural" in k or "deep learning" in k:
        return {
            "title": t,
            "children": [
                node("Architecture", ["Input layer", "Hidden layers", "Output layer"]),
                node("Training", ["Forward pass", "Loss", "Backpropagation"]),
                node("Activations", ["ReLU", "Sigmoid", "Softmax"]),
                node("Regularization", ["Dropout", "L2", "BatchNorm"]),
                node("Applications", ["Vision", "NLP", "Recommendation"]),
            ],
        }
    if "data preprocessing" in k or "preprocessing" in k:
        return {
            "title": t,
            "children": [
                node("Data Cleaning", ["Missing values", "Duplicates", "Outliers"]),
                node("Feature Prep", ["Encoding", "Scaling", "Feature selection"]),
                node("Splitting", ["Train/Validation/Test", "Stratification", "Leakage checks"]),
                node("Pipelines", ["scikit-learn Pipeline", "Reproducibility", "Versioning"]),
                node("Quality Checks", ["Drift checks", "Bias checks", "Schema validation"]),
            ],
        }
    if "transformer" in k or "attention" in k:
        return {
            "title": t,
            "children": [
                node("Core Blocks", ["Self-attention", "Feed-forward", "Residual + Norm"]),
                node("Attention Math", ["Q-K-V", "Scaled dot-product", "Multi-head"]),
                node("Token Handling", ["Embeddings", "Positional encoding", "Masking"]),
                node("Training", ["Pretraining", "Fine-tuning", "Prompting"]),
                node("Use Cases", ["Chat", "Translation", "Code generation"]),
            ],
        }
    if "regression" in k:
        return {
            "title": t,
            "children": [
                node("Problem Setup", ["Continuous target", "Features", "Baseline"]),
                node("Models", ["Linear", "Ridge/Lasso", "Tree-based"]),
                node("Metrics", ["MAE", "MSE/RMSE", "R2"]),
                node("Diagnostics", ["Residual analysis", "Multicollinearity", "Overfitting"]),
                node("Deployment", ["Monitoring error", "Retraining", "Feature drift"]),
            ],
        }

    words = [w.strip().title() for w in re.split(r"[^a-zA-Z0-9]+", t) if w.strip()]
    anchors = words[:3] if words else ["Concept", "Methods", "Applications"]
    return {
        "title": t,
        "children": [
            node("Foundations", [f"{anchors[0]} basics", "Key definitions", "Prerequisites"]),
            node("Methods", [f"{anchors[-1]} techniques", "Workflow", "Tooling"]),
            node("Evaluation", ["Metrics", "Validation", "Error analysis"]),
            node("Pitfalls", ["Overfitting", "Data leakage", "Bias"]),
            node("Applications", ["Real-world examples", "Deployment", "Monitoring"]),
        ],
    }


def parse_date(value: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            first_name TEXT,
            last_name TEXT,
            password_hash TEXT,
            learning_style TEXT,
            target_level TEXT,
            bio TEXT,
            avatar_text TEXT,
            created_at TEXT NOT NULL,
            last_login_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            feature TEXT NOT NULL,
            input_text TEXT,
            output_text TEXT,
            provider TEXT,
            model_used TEXT,
            meta_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS password_reset_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            code TEXT NOT NULL,
            expires_ts INTEGER NOT NULL,
            verified_at TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    ensure_column(conn, "users", "password_hash", "TEXT")
    ensure_column(conn, "users", "learning_style", "TEXT")
    ensure_column(conn, "users", "target_level", "TEXT")
    ensure_column(conn, "users", "bio", "TEXT")
    ensure_column(conn, "users", "avatar_text", "TEXT")
    conn.commit()
    conn.close()


def serialize_user(user: sqlite3.Row) -> Dict[str, Any]:
    full_name = f"{(user['first_name'] or '').strip()} {(user['last_name'] or '').strip()}".strip()
    avatar = clean_text(user["avatar_text"] or "", max_len=2).upper()
    if not avatar:
        avatar = (full_name[:1] or (user["email"][:1] if user["email"] else "L")).upper()
    return {
        "id": user["id"],
        "email": user["email"],
        "first_name": user["first_name"] or "",
        "last_name": user["last_name"] or "",
        "full_name": full_name or "Learner",
        "learning_style": user["learning_style"] or "Text & Code",
        "target_level": user["target_level"] or "intermediate",
        "bio": user["bio"] or "",
        "avatar_text": avatar,
        "created_at": user["created_at"],
        "last_login_at": user["last_login_at"],
    }


def get_user_by_email(email: str) -> Optional[sqlite3.Row]:
    return get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_id(user_id: int) -> Optional[sqlite3.Row]:
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def touch_last_login(user_id: int) -> None:
    conn = get_db()
    conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (utcnow_iso(), user_id))
    conn.commit()


def upsert_user(email: str, first_name: str, last_name: str, password_hash: Optional[str] = None) -> sqlite3.Row:
    conn = get_db()
    now = utcnow_iso()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row:
        updates = [first_name, last_name, now]
        sql = "UPDATE users SET first_name=?, last_name=?, last_login_at=?"
        if password_hash:
            sql += ", password_hash=?"
            updates.append(password_hash)
        sql += " WHERE id=?"
        updates.append(row["id"])
        conn.execute(sql, tuple(updates))
    else:
        conn.execute(
            """
            INSERT INTO users (email, first_name, last_name, password_hash, learning_style, target_level, bio, avatar_text, created_at, last_login_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (email, first_name, last_name, password_hash, "Text & Code", "intermediate", "", "", now, now),
        )
    conn.commit()
    return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def build_user_summary(user_id: int, level: str) -> Dict[str, Any]:
    conn = get_db()
    total_actions = int(
        conn.execute("SELECT COUNT(*) AS c FROM ai_history WHERE user_id = ?", (user_id,)).fetchone()["c"]
    )
    by_feature_rows = conn.execute(
        "SELECT feature, COUNT(*) AS c FROM ai_history WHERE user_id = ? GROUP BY feature",
        (user_id,),
    ).fetchall()
    by_feature = {row["feature"]: int(row["c"]) for row in by_feature_rows}

    level_key = level if level in LEVEL_TOPIC_TOTAL else "intermediate"
    topic_total = LEVEL_TOPIC_TOTAL[level_key]
    topic_rows = conn.execute(
        """
        SELECT input_text, feature
        FROM ai_history
        WHERE user_id = ? AND feature IN ('topic_explain', 'mindmap')
        """,
        (user_id,),
    ).fetchall()
    unique_topics = set()
    for row in topic_rows:
        input_text = clean_text(row["input_text"] or "", max_len=200)
        if row["feature"] == "topic_explain":
            unique_topics.add(input_text.split("[")[0].strip().lower())
        elif input_text:
            unique_topics.add(input_text.strip().lower())
    topics_completed = min(topic_total, len([t for t in unique_topics if t]))
    progress_pct = int((topics_completed / max(1, topic_total)) * 100)

    rows = conn.execute(
        "SELECT created_at FROM ai_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 300",
        (user_id,),
    ).fetchall()
    day_set = set()
    for row in rows:
        if row["created_at"]:
            day_set.add(row["created_at"][:10])

    today = datetime.now(timezone.utc).date()
    streak = 0
    cur = today
    while cur.isoformat() in day_set:
        streak += 1
        cur = cur.fromordinal(cur.toordinal() - 1)

    daily = {}
    for i in range(6, -1, -1):
        d = today.fromordinal(today.toordinal() - i).isoformat()
        daily[d] = 0
    for row in rows:
        d = (row["created_at"] or "")[:10]
        if d in daily:
            daily[d] += 1

    total_xp = total_actions * 10
    quiz_accuracy = None

    recent_rows = conn.execute(
        """
        SELECT feature, input_text, created_at
        FROM ai_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 8
        """,
        (user_id,),
    ).fetchall()
    activities = []
    for row in recent_rows:
        title = row["feature"].replace("_", " ").title()
        snippet = clean_text(row["input_text"] or "", max_len=70)
        activities.append(
            {
                "title": title,
                "snippet": snippet,
                "created_at": row["created_at"],
            }
        )

    return {
        "topics_completed": topics_completed,
        "topic_total": topic_total,
        "progress_pct": progress_pct,
        "streak_days": streak,
        "xp": total_xp,
        "quiz_accuracy": quiz_accuracy,
        "feature_counts": by_feature,
        "daily_activity": [{"day": k, "count": v} for k, v in daily.items()],
        "recent_activity": activities,
    }


def build_curriculum(level: str) -> Dict[str, Any]:
    level_key = level if level in CURRICULUM_BY_LEVEL else "intermediate"
    source_phases = CURRICULUM_BY_LEVEL[level_key]
    phases: List[Dict[str, Any]] = []
    order = 0
    for phase in source_phases:
        topic_items = []
        for topic_title in phase["topics"]:
            order += 1
            topic_items.append(
                {
                    "id": f"{level_key}-{order}",
                    "order": order,
                    "title": topic_title,
                    "phase_num": phase["num"],
                    "phase_title": phase["title"],
                }
            )
        phases.append(
            {
                "num": phase["num"],
                "title": phase["title"],
                "topic_count": len(topic_items),
                "topics": topic_items,
            }
        )
    return {"level": level_key, "topic_total": order, "phases": phases}


def save_history(
    user_id: int,
    feature: str,
    input_text: str,
    output_text: str,
    provider: str,
    model_used: str,
    meta: Optional[Dict[str, Any]] = None,
) -> None:
    conn = get_db()
    conn.execute(
        """
        INSERT INTO ai_history (user_id, feature, input_text, output_text, provider, model_used, meta_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            feature,
            input_text,
            output_text,
            provider,
            model_used,
            json.dumps(meta or {}),
            utcnow_iso(),
        ),
    )
    conn.commit()


RATE_BUCKETS: Dict[str, deque] = defaultdict(deque)


def check_rate_limit(identity: str, endpoint: str, limit: int = 30, window_sec: int = 60) -> bool:
    key = f"{identity}:{endpoint}"
    now = time.time()
    bucket = RATE_BUCKETS[key]
    while bucket and (now - bucket[0]) > window_sec:
        bucket.popleft()
    if len(bucket) >= limit:
        return False
    bucket.append(now)
    return True


app = Flask(__name__, template_folder=".")
app.config["MAX_CONTENT_LENGTH"] = MAX_AUDIO_BYTES + (1 * 1024 * 1024)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-change-this-secret")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "0") == "1",
)
init_db()


@app.teardown_appcontext
def close_db(_: Optional[BaseException]) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.before_request
def api_rate_limit() -> Optional[Response]:
    if request.path.startswith("/api/"):
        client = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
        if not check_rate_limit(client, request.path):
            return jsonify({"ok": False, "error": "Rate limit exceeded. Please wait and retry."}), 429
    return None


def api_error(message: str, status: int = 400) -> Tuple[Response, int]:
    return jsonify({"ok": False, "error": message}), status


def normalize_result_url(url: str) -> str:
    if "duckduckgo.com/l/?" in url:
        parsed = urlparse(url)
        q = parse_qs(parsed.query).get("uddg")
        if q:
            return unquote(q[0])
    return url


def is_trusted_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return any(host == d or host.endswith("." + d) for d in TRUSTED_SOURCE_DOMAINS)


def search_trusted_sources(query: str, limit: int = 6) -> List[Dict[str, str]]:
    search_url = f"https://duckduckgo.com/html/?q={requests.utils.quote(query)}"
    try:
        resp = HTTP.get(search_url, timeout=(5, 15))
    except Exception:
        return []
    if resp.status_code >= 400:
        return []
    html_text = resp.text

    title_matches = re.findall(
        r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    snippet_matches = re.findall(
        r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>|<div[^>]*class="result__snippet"[^>]*>(.*?)</div>',
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    snippets: List[str] = []
    for s1, s2 in snippet_matches:
        raw = s1 or s2
        clean = re.sub(r"<[^>]+>", "", raw).strip()
        if clean:
            snippets.append(clean)

    results: List[Dict[str, str]] = []
    for idx, (raw_url, raw_title) in enumerate(title_matches):
        url = normalize_result_url(raw_url)
        if not is_trusted_url(url):
            continue
        title = re.sub(r"<[^>]+>", "", raw_title).strip()
        snippet = snippets[idx] if idx < len(snippets) else ""
        results.append({"title": title, "url": url, "snippet": snippet})
        if len(results) >= limit:
            break
    return results


def send_reset_email(email: str, code: str) -> Tuple[bool, str]:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_from = os.getenv("SMTP_FROM_EMAIL", "").strip()
    smtp_tls = os.getenv("SMTP_USE_TLS", "1") == "1"

    if not smtp_host or not smtp_from:
        return False, "smtp_not_configured"

    msg = EmailMessage()
    msg["Subject"] = "LearnSphere Password Reset Code"
    msg["From"] = smtp_from
    msg["To"] = email
    msg.set_content(
        f"Your LearnSphere verification code is: {code}\n\n"
        "This code will expire in 15 minutes."
    )

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            if smtp_tls:
                server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True, "sent"
    except Exception:
        return False, "smtp_send_failed"


def require_user() -> Tuple[Optional[int], Optional[Tuple[Response, int]]]:
    user_id = session.get("user_id")
    if not user_id:
        return None, api_error("Please sign in to use AI features.", 401)
    return int(user_id), None


@app.route("/")
def home() -> str:
    return render_template("index.html")


@app.route("/css/<path:filename>")
def css_static(filename: str):
    return send_from_directory(os.path.join(BASE_DIR, "css"), filename)


@app.route("/js/<path:filename>")
def js_static(filename: str):
    return send_from_directory(os.path.join(BASE_DIR, "js"), filename)


@app.route("/assets/<path:filename>")
def assets_static(filename: str):
    assets_dir = os.path.join(BASE_DIR, "assets")
    if not os.path.isdir(assets_dir):
        abort(404)
    return send_from_directory(assets_dir, filename)


@app.post("/api/auth/login")
def auth_login():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    first_name = clean_text(payload.get("first_name", ""), max_len=120)
    last_name = clean_text(payload.get("last_name", ""), max_len=120)
    password = clean_text(payload.get("password", ""), max_len=256)

    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)
    # Backward-compatible login endpoint: if password exists, authenticate.
    existing = get_user_by_email(email)
    if password:
        if not existing or not existing["password_hash"] or not check_password_hash(existing["password_hash"], password):
            return api_error("Invalid email or password.", 401)
        touch_last_login(existing["id"])
        user = get_user_by_id(existing["id"])
    else:
        user = upsert_user(email, first_name, last_name)
    session["user_id"] = user["id"]
    session["email"] = user["email"]
    return jsonify({"ok": True, "user": serialize_user(user)})


@app.post("/api/auth/signup")
def auth_signup():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    first_name = clean_text(payload.get("first_name", ""), max_len=120)
    last_name = clean_text(payload.get("last_name", ""), max_len=120)
    password = clean_text(payload.get("password", ""), max_len=256)

    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)
    if not first_name or not last_name:
        return api_error("First and last name are required.", 400)
    if len(password) < 8:
        return api_error("Password must be at least 8 characters.", 400)

    existing = get_user_by_email(email)
    if existing and existing["password_hash"]:
        return api_error("Account already exists. Please sign in.", 409)

    hashed = generate_password_hash(password)
    user = upsert_user(email, first_name, last_name, password_hash=hashed)
    session["user_id"] = user["id"]
    session["email"] = user["email"]
    return jsonify({"ok": True, "user": serialize_user(user)})


@app.post("/api/auth/signin")
def auth_signin():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    password = clean_text(payload.get("password", ""), max_len=256)
    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)
    if not password:
        return api_error("Password is required.", 400)

    user = get_user_by_email(email)
    if not user:
        return api_error("Invalid email or password.", 401)
    # Legacy-compatibility migration: older accounts may exist without password.
    # First successful sign-in can set a password hash for those users.
    if not user["password_hash"]:
        hashed = generate_password_hash(password)
        get_db().execute("UPDATE users SET password_hash = ? WHERE id = ?", (hashed, user["id"]))
        get_db().commit()
    elif not check_password_hash(user["password_hash"], password):
        return api_error("Invalid email or password.", 401)

    touch_last_login(user["id"])
    user = get_user_by_id(user["id"])
    session["user_id"] = user["id"]
    session["email"] = user["email"]
    return jsonify({"ok": True, "user": serialize_user(user)})


@app.post("/api/auth/forgot/request")
def auth_forgot_request():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)

    code = f"{random.randint(0, 999999):06d}"
    expires_ts = int(time.time()) + (15 * 60)
    conn = get_db()
    conn.execute("DELETE FROM password_reset_codes WHERE email = ?", (email,))
    conn.execute(
        """
        INSERT INTO password_reset_codes (email, code, expires_ts, verified_at, created_at)
        VALUES (?, ?, ?, NULL, ?)
        """,
        (email, code, expires_ts, utcnow_iso()),
    )
    conn.commit()

    sent, status = send_reset_email(email, code)
    allow_dev_code = os.getenv("ALLOW_DEV_EMAIL_CODE", "1") == "1"

    response: Dict[str, Any] = {
        "ok": True,
        "message": "Verification code sent.",
        "delivery": "smtp" if sent else "dev",
    }
    if (not sent) and allow_dev_code:
        response["dev_code"] = code
        response["message"] = "Email service unavailable. Using development code."
    elif not sent:
        return api_error("Email service unavailable. Please try again later.", 503)

    return jsonify(response)


@app.post("/api/auth/forgot/verify")
def auth_forgot_verify():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    code = clean_text(payload.get("code", ""), max_len=6)
    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)
    if not code.isdigit() or len(code) != 6:
        return api_error("Invalid verification code.", 400)

    row = get_db().execute(
        """
        SELECT id, expires_ts FROM password_reset_codes
        WHERE email = ? AND code = ?
        ORDER BY id DESC LIMIT 1
        """,
        (email, code),
    ).fetchone()
    if not row:
        return api_error("Incorrect verification code.", 400)
    if int(row["expires_ts"]) < int(time.time()):
        return api_error("Verification code expired.", 400)

    get_db().execute("UPDATE password_reset_codes SET verified_at = ? WHERE id = ?", (utcnow_iso(), row["id"]))
    get_db().commit()
    return jsonify({"ok": True, "message": "Code verified."})


@app.post("/api/auth/forgot/reset")
def auth_forgot_reset():
    payload = request.get_json(silent=True) or {}
    email = clean_text(payload.get("email", ""), max_len=255).lower()
    new_password = clean_text(payload.get("new_password", ""), max_len=256)
    if "@" not in email or "." not in email:
        return api_error("Invalid email address.", 400)
    if len(new_password) < 8:
        return api_error("Password must be at least 8 characters.", 400)

    row = get_db().execute(
        """
        SELECT id, expires_ts, verified_at FROM password_reset_codes
        WHERE email = ?
        ORDER BY id DESC LIMIT 1
        """,
        (email,),
    ).fetchone()
    if not row:
        return api_error("No reset request found. Request a new code.", 400)
    if int(row["expires_ts"]) < int(time.time()):
        return api_error("Verification session expired. Request a new code.", 400)
    if not row["verified_at"]:
        return api_error("Please verify code before resetting password.", 400)

    user = get_user_by_email(email)
    if not user:
        return api_error("No account found for this email.", 404)

    new_hash = generate_password_hash(new_password)
    conn = get_db()
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user["id"]))
    conn.execute("DELETE FROM password_reset_codes WHERE email = ?", (email,))
    conn.commit()
    return jsonify({"ok": True, "message": "Password reset successful."})


@app.post("/api/auth/logout")
def auth_logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/auth/session")
def auth_session():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"ok": True, "logged_in": False, "user": None})
    user = get_user_by_id(int(user_id))
    if not user:
        session.clear()
        return jsonify({"ok": True, "logged_in": False, "user": None})
    return jsonify({"ok": True, "logged_in": True, "user": serialize_user(user)})


@app.get("/api/profile")
def api_profile_get():
    user_id, err = require_user()
    if err:
        return err
    user = get_user_by_id(user_id)
    if not user:
        return api_error("User not found.", 404)
    profile = serialize_user(user)
    profile["summary"] = build_user_summary(user_id, profile["target_level"])
    return jsonify({"ok": True, "profile": profile})


@app.post("/api/profile")
def api_profile_update():
    user_id, err = require_user()
    if err:
        return err
    payload = request.get_json(silent=True) or {}
    first_name = clean_text(payload.get("first_name", ""), max_len=120)
    last_name = clean_text(payload.get("last_name", ""), max_len=120)
    learning_style = clean_text(payload.get("learning_style", ""), max_len=80)
    target_level = clean_text(payload.get("target_level", ""), max_len=40).lower()
    bio = clean_text(payload.get("bio", ""), max_len=500)
    avatar_text = clean_text(payload.get("avatar_text", ""), max_len=2).upper()
    if target_level not in LEVEL_TOPIC_TOTAL:
        target_level = "intermediate"

    conn = get_db()
    conn.execute(
        """
        UPDATE users
        SET first_name=?, last_name=?, learning_style=?, target_level=?, bio=?, avatar_text=?
        WHERE id=?
        """,
        (first_name, last_name, learning_style, target_level, bio, avatar_text, user_id),
    )
    conn.commit()
    user = get_user_by_id(user_id)
    return jsonify({"ok": True, "profile": serialize_user(user)})


@app.get("/api/dashboard/summary")
def api_dashboard_summary():
    user_id, err = require_user()
    if err:
        return err
    user = get_user_by_id(user_id)
    if not user:
        return api_error("User not found.", 404)
    level = (user["target_level"] or "intermediate").lower()
    summary = build_user_summary(user_id, level)
    return jsonify({"ok": True, "summary": summary})


@app.get("/api/curriculum")
def api_curriculum():
    user_id, err = require_user()
    if err:
        return err
    user = get_user_by_id(user_id)
    if not user:
        return api_error("User not found.", 404)
    requested_level = clean_text(request.args.get("level", ""), max_len=40).lower()
    level = requested_level if requested_level in CURRICULUM_BY_LEVEL else (user["target_level"] or "intermediate")
    return jsonify({"ok": True, "curriculum": build_curriculum(level)})


@app.get("/api/leaderboard")
def api_leaderboard():
    conn = get_db()
    rows = conn.execute(
        """
        SELECT
            u.id,
            u.first_name,
            u.last_name,
            u.email,
            u.avatar_text,
            COALESCE(COUNT(h.id), 0) AS actions
        FROM users u
        LEFT JOIN ai_history h ON h.user_id = u.id
        GROUP BY u.id
        ORDER BY actions DESC, u.id ASC
        LIMIT 20
        """
    ).fetchall()
    items = []
    for idx, row in enumerate(rows, start=1):
        name = f"{(row['first_name'] or '').strip()} {(row['last_name'] or '').strip()}".strip() or row["email"]
        avatar = clean_text(row["avatar_text"] or "", max_len=2).upper() or name[:1].upper()
        actions = int(row["actions"])
        items.append(
            {"rank": idx, "user_id": row["id"], "name": name, "avatar": avatar, "actions": actions, "xp": actions * 10}
        )

    me = None
    session_id = session.get("user_id")
    if session_id:
        for item in items:
            if int(item["user_id"]) == int(session_id):
                me = item
                break
    return jsonify({"ok": True, "items": items, "me": me})


@app.post("/api/chat")
def api_chat():
    user_id, err = require_user()
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    message = clean_text(payload.get("message", ""), max_len=3000)
    raw_history = payload.get("history", [])
    if not message:
        return api_error("Message is required.", 400)
    if not isinstance(raw_history, list):
        raw_history = []

    history: List[Dict[str, str]] = []
    for item in raw_history[:16]:
        if isinstance(item, dict):
            history.append(
                {"role": clean_text(item.get("role", ""), 20), "content": clean_text(item.get("content", ""), 3000)}
            )

    try:
        result = PROVIDERS.chat(message, history)
    except ProviderError as e:
        answer = fallback_chat_answer(message)
        token_est = estimate_tokens(message + " " + answer)
        save_history(
            user_id=user_id,
            feature="chat",
            input_text=message,
            output_text=answer,
            provider="local-fallback",
            model_used="rule-based",
            meta={"degraded": True, "reason": str(e)},
        )
        return jsonify(
            {
                "ok": True,
                "answer": answer,
                "model_used": "rule-based",
                "provider": "local-fallback",
                "token_estimate": token_est,
                "degraded": True,
            }
        )

    answer = result["answer"]
    token_est = estimate_tokens(message + " " + answer)
    save_history(
        user_id=user_id,
        feature="chat",
        input_text=message,
        output_text=answer,
        provider=result["provider"],
        model_used=result["model_used"],
        meta={"token_estimate": token_est, "usage": result.get("usage", {})},
    )

    return jsonify(
        {
            "ok": True,
            "answer": answer,
            "model_used": result["model_used"],
            "provider": result["provider"],
            "token_estimate": token_est,
        }
    )


@app.post("/api/chat/public")
def api_chat_public():
    payload = request.get_json(silent=True) or {}
    message = clean_text(payload.get("message", ""), max_len=3000)
    raw_history = payload.get("history", [])
    if not message:
        return api_error("Message is required.", 400)
    if not isinstance(raw_history, list):
        raw_history = []

    history: List[Dict[str, str]] = []
    for item in raw_history[:12]:
        if isinstance(item, dict):
            history.append(
                {"role": clean_text(item.get("role", ""), 20), "content": clean_text(item.get("content", ""), 3000)}
            )

    try:
        result = PROVIDERS.chat(message, history)
        answer = result["answer"]
        provider = result["provider"]
        model_used = result["model_used"]
        degraded = False
    except ProviderError:
        answer = fallback_chat_answer(message)
        provider = "local-fallback"
        model_used = "rule-based"
        degraded = True

    token_est = estimate_tokens(message + " " + answer)
    return jsonify(
        {
            "ok": True,
            "answer": answer,
            "provider": provider,
            "model_used": model_used,
            "token_estimate": token_est,
            "degraded": degraded,
        }
    )


@app.post("/api/topic/explain")
def api_topic_explain():
    payload = request.get_json(silent=True) or {}
    topic = clean_text(payload.get("topic", ""), max_len=200)
    explanation_type = clean_text(payload.get("explanation_type", ""), max_len=40).lower() or "written"
    level = clean_text(payload.get("level", ""), max_len=40) or "intermediate"
    if not topic:
        return api_error("Topic is required.", 400)

    search_query = f"{topic} machine learning {explanation_type} tutorial"
    sources = search_trusted_sources(search_query, limit=6)
    source_lines = "\n".join(
        [f"- {s['title']} ({s['url']}): {s['snippet']}" for s in sources]
    ) or "- No trusted-source snippets available."

    prompt = (
        f"Topic: {topic}\n"
        f"Learning level: {level}\n"
        f"Explanation type requested: {explanation_type}\n\n"
        "Use the source snippets below as grounding. Provide a practical explanation.\n"
        "If explanation_type is code, include runnable Python.\n"
        "If visual, describe a step-by-step diagram.\n"
        "If audio, write a narration script.\n\n"
        f"Trusted source snippets:\n{source_lines}"
    )

    try:
        result = PROVIDERS.chat(prompt, history=[])
    except ProviderError as e:
        fallback = local_topic_explanation(topic, explanation_type, level, sources)
        result = {"answer": fallback, "model_used": "rule-based", "provider": "local-fallback"}

    user_id = session.get("user_id")
    if user_id:
        save_history(
            user_id=int(user_id),
            feature="topic_explain",
            input_text=f"{topic} [{explanation_type}]",
            output_text=result["answer"],
            provider=result["provider"],
            model_used=result["model_used"],
            meta={"level": level, "sources_count": len(sources)},
        )

    return jsonify(
        {
            "ok": True,
            "content": result["answer"],
            "model_used": result["model_used"],
            "provider": result["provider"],
            "sources": [{"title": s["title"], "url": s["url"]} for s in sources],
        }
    )


@app.post("/api/transcribe")
def api_transcribe():
    user_id, err = require_user()
    if err:
        return err

    if "audio" not in request.files:
        return api_error("Audio file is required.", 400)
    file = request.files["audio"]
    if not file or not file.filename:
        return api_error("Invalid audio upload.", 400)

    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        return api_error("Unsupported audio type.", 400)

    content = file.read()
    if not content:
        return api_error("Uploaded audio is empty.", 400)
    if len(content) > MAX_AUDIO_BYTES:
        return api_error("Audio exceeds file size limit.", 413)

    try:
        result = PROVIDERS.transcribe(filename, content)
    except ProviderError as e:
        text = (
            "Auto-transcription is temporarily unavailable. "
            "Please type your question in Chat and continue instantly."
        )
        save_history(
            user_id=user_id,
            feature="transcribe",
            input_text=filename,
            output_text=text,
            provider="local-fallback",
            model_used="none",
            meta={"degraded": True, "reason": str(e), "bytes": len(content)},
        )
        return jsonify(
            {"ok": True, "text": text, "model_used": "none", "provider": "local-fallback", "degraded": True}
        )

    text = result["text"]
    save_history(
        user_id=user_id,
        feature="transcribe",
        input_text=filename,
        output_text=text,
        provider=result["provider"],
        model_used=result["model_used"],
        meta={"bytes": len(content)},
    )

    return jsonify(
        {
            "ok": True,
            "text": text,
            "model_used": result["model_used"],
            "provider": result["provider"],
        }
    )


@app.post("/api/tts")
def api_tts():
    user_id, err = require_user()
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    text = clean_text(payload.get("text", ""), max_len=2000)
    if not text:
        return api_error("Text is required for TTS.", 400)

    try:
        audio_bytes, meta = PROVIDERS.tts(text)
    except ProviderError as e:
        return api_error(f"TTS unavailable right now. {str(e)}", 503)

    save_history(
        user_id=user_id,
        feature="tts",
        input_text=text,
        output_text=f"audio_bytes={len(audio_bytes)}",
        provider=meta["provider"],
        model_used=meta["model_used"],
        meta={"bytes": len(audio_bytes)},
    )

    bio = io.BytesIO(audio_bytes)
    bio.seek(0)
    resp = send_file(
        bio,
        mimetype="audio/mpeg",
        as_attachment=False,
        download_name="learnsphere-tts.mp3",
        max_age=0,
    )
    resp.headers["X-Provider"] = meta["provider"]
    resp.headers["X-Model-Used"] = meta["model_used"]
    return resp


@app.post("/api/mindmap")
def api_mindmap():
    user_id, err = require_user()
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    topic = clean_text(payload.get("topic", ""), max_len=200)
    if not topic:
        return api_error("Topic is required.", 400)

    try:
        result = PROVIDERS.mindmap(topic)
    except ProviderError as e:
        tree = fallback_mindmap(topic)
        result = {
            "tree": tree,
            "mermaid": to_mermaid_mindmap(tree),
            "model_used": "rule-based",
            "provider": "local-fallback",
            "usage": {"degraded": True, "reason": str(e)},
        }

    save_history(
        user_id=user_id,
        feature="mindmap",
        input_text=topic,
        output_text=json.dumps(result["tree"]),
        provider=result["provider"],
        model_used=result["model_used"],
        meta={"usage": result.get("usage", {})},
    )

    return jsonify(
        {
            "ok": True,
            "tree": result["tree"],
            "mermaid": result["mermaid"],
            "model_used": result["model_used"],
            "provider": result["provider"],
        }
    )


@app.post("/api/quiz")
def api_quiz():
    payload = request.get_json(silent=True) or {}
    topic = clean_text(payload.get("topic", ""), max_len=200) or "Machine Learning Basics"
    num_questions = int(payload.get("num_questions", 5) or 5)
    num_questions = max(3, min(10, num_questions))

    questions = local_quiz(topic, num_questions=num_questions)
    provider = "local-fallback"
    model_used = "rule-based"

    try:
        prompt = (
            "Generate a JSON object with key 'questions'. "
            "Each item must have: question, options (4), answer_index (0-3), explanation. "
            f"Topic: {topic}. Count: {num_questions}. Keep it beginner-friendly but accurate."
        )
        chat = PROVIDERS.chat(prompt, history=[])
        raw = chat.get("answer", "")
        parsed = None
        try:
            parsed = json.loads(raw)
        except Exception:
            s = raw.find("{")
            e = raw.rfind("}")
            if s != -1 and e != -1 and e > s:
                parsed = json.loads(raw[s : e + 1])
        if parsed and isinstance(parsed.get("questions"), list):
            clean_q = []
            for q in parsed["questions"][:num_questions]:
                if not isinstance(q, dict):
                    continue
                qq = clean_text(q.get("question", ""), max_len=300)
                opts = q.get("options", [])
                if not qq or not isinstance(opts, list) or len(opts) < 4:
                    continue
                options = [clean_text(o, max_len=120) for o in opts[:4]]
                try:
                    ans = int(q.get("answer_index", 0))
                except Exception:
                    ans = 0
                ans = max(0, min(3, ans))
                exp = clean_text(q.get("explanation", ""), max_len=400)
                clean_q.append({"question": qq, "options": options, "answer_index": ans, "explanation": exp})
            if len(clean_q) >= 3:
                questions = clean_q
                provider = chat.get("provider", provider)
                model_used = chat.get("model_used", model_used)
    except Exception:
        pass

    user_id = session.get("user_id")
    if user_id:
        save_history(
            user_id=int(user_id),
            feature="quiz_generate",
            input_text=topic,
            output_text=f"questions={len(questions)}",
            provider=provider,
            model_used=model_used,
            meta={"count": len(questions)},
        )

    return jsonify({"ok": True, "questions": questions, "topic": topic, "provider": provider, "model_used": model_used})


@app.get("/api/history")
def api_history():
    user_id, err = require_user()
    if err:
        return err
    feature = clean_text(request.args.get("feature", ""), max_len=40)
    conn = get_db()
    if feature:
        rows = conn.execute(
            """
            SELECT id, feature, input_text, output_text, provider, model_used, meta_json, created_at
            FROM ai_history
            WHERE user_id = ? AND feature = ?
            ORDER BY id DESC
            LIMIT 100
            """,
            (user_id, feature),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT id, feature, input_text, output_text, provider, model_used, meta_json, created_at
            FROM ai_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 100
            """,
            (user_id,),
        ).fetchall()
    data = []
    for row in rows:
        data.append(
            {
                "id": row["id"],
                "feature": row["feature"],
                "input_text": row["input_text"],
                "output_text": row["output_text"],
                "provider": row["provider"],
                "model_used": row["model_used"],
                "meta": json.loads(row["meta_json"] or "{}"),
                "created_at": row["created_at"],
            }
        )
    return jsonify({"ok": True, "items": data})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "0") == "1")
