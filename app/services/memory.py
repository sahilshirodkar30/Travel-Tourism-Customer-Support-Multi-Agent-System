
import os
import time
import logging

from functools import lru_cache
from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from pinecone.exceptions import PineconeApiException
from langchain_huggingface import HuggingFaceEmbeddings


ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def initialize_index(pc, timeout=180):

    name = os.getenv(
        "PINECONE_INDEX_NAME",
        "travel-support-memory-minilm"
    )

    if name not in pc.list_indexes().names():
        try:
            pc.create_index(
                name=name,
                dimension=384,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=os.getenv("PINECONE_CLOUD", "aws"),
                    region=os.getenv("PINECONE_REGION", "us-east-1")
                ),
                timeout=timeout
            )

        except PineconeApiException as exc:
            if exc.status != 409:
                raise

    deadline = time.monotonic() + timeout

    while True:

        info = pc.describe_index(name)

        print("\n--- Pinecone Index Details ---")
        print("Name:", name)
        print("Dimension:", info.dimension)
        print("Metric:", info.metric)
        print("Vector type:", info.vector_type)
        print("Ready:", info.status["ready"])

        if (
            info.dimension != 384
            or info.metric != "cosine"
            or info.vector_type != "dense"
        ):
            raise RuntimeError(
                f"Incorrect Pinecone index configuration: "
                f"dimension={info.dimension}, "
                f"metric={info.metric}, "
                f"vector_type={info.vector_type}. "
                f"Expected 384, cosine, dense."
            )

        if info.status["ready"]:
            logging.info("Pinecone index %s is ready", name)
            return pc.Index(host=info.host)

        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Pinecone index {name} is not ready."
            )

        time.sleep(2)


@lru_cache(maxsize=1)
def clients():

    api_key = os.getenv("PINECONE_API_KEY")

    if not api_key:
        raise RuntimeError("PINECONE_API_KEY is missing")

    pc = Pinecone(api_key=api_key.strip())

    embed = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

    index = initialize_index(pc)

    return index, embed


def recall(session, question):
    print("[DEBUG] Memory recall started")

    index, embed = clients()

    matches = index.query(
        namespace=session,
        vector=embed.embed_query(question),
        top_k=4,
        include_metadata=True
    ).matches

    print("[DEBUG] Memory recall successful")

    return "\n".join(
        m.metadata.get("text", "")
        for m in matches
        if m.metadata
    )


def remember(session, question, answer):

    index, embed = clients()

    text = f"User: {question}\nAssistant: {answer}"[:6000]

    index.upsert(
        namespace=session,
        vectors=[{
            "id": str(uuid4()),
            "values": embed.embed_query(text),
            "metadata": {
                "text": text,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        }]
    )
