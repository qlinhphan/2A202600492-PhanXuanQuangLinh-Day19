from __future__ import annotations

import argparse
import csv
import json
import os
import re
import textwrap
import urllib.error
import urllib.request
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import networkx as nx


ENTITY_TYPES = {
    "OpenAI": "Company",
    "Microsoft": "Company",
    "Google": "Company",
    "DeepMind": "Company",
    "YouTube": "Company",
    "Amazon": "Company",
    "Anthropic": "Company",
    "NVIDIA": "Company",
    "Meta": "Company",
    "Apple": "Company",
    "Beats": "Company",
    "Netflix": "Company",
    "Sam Altman": "Person",
    "Elon Musk": "Person",
    "Greg Brockman": "Person",
    "Ilya Sutskever": "Person",
    "Wojciech Zaremba": "Person",
    "John Schulman": "Person",
    "Satya Nadella": "Person",
    "Demis Hassabis": "Person",
    "Sundar Pichai": "Person",
    "Neal Mohan": "Person",
    "Andy Jassy": "Person",
    "Dario Amodei": "Person",
    "Daniela Amodei": "Person",
    "Jensen Huang": "Person",
    "Mark Zuckerberg": "Person",
    "Tim Cook": "Person",
    "Ted Sarandos": "Person",
    "San Francisco": "Location",
    "Redmond": "Location",
    "London": "Location",
    "Mountain View": "Location",
    "San Bruno": "Location",
    "Seattle": "Location",
    "Santa Clara": "Location",
    "Menlo Park": "Location",
    "Cupertino": "Location",
    "Culver City": "Location",
    "Los Gatos": "Location",
    "Llama 3": "Product",
    "Whole Foods": "Company",
    "AI infrastructure": "Concept",
}


QUESTION_GROUND_TRUTH = {
    "Which company invested in OpenAI and who leads that company?": "Microsoft invested in OpenAI, and Satya Nadella leads Microsoft.",
    "Where is the company that acquired DeepMind headquartered?": "Google acquired DeepMind, and Google is headquartered in Mountain View.",
    "What connects Amazon and Anthropic?": "Amazon invested 4 billion dollars in Anthropic in 2023.",
    "Who leads the company partnered with Microsoft on AI infrastructure?": "NVIDIA partnered with Microsoft on AI infrastructure, and Jensen Huang leads NVIDIA.",
    "Which city is home to the company led by Sam Altman?": "Sam Altman leads OpenAI, which is headquartered in San Francisco.",
    "Who founded the company led by Sam Altman?": "OpenAI is led by Sam Altman and was founded by Sam Altman, Elon Musk, Greg Brockman, Ilya Sutskever, Wojciech Zaremba, and John Schulman.",
    "Which company owns YouTube and where is it headquartered?": "Google owns YouTube and is headquartered in Mountain View.",
    "Who is the CEO of the company headquartered in Redmond?": "Microsoft is headquartered in Redmond, and Satya Nadella is its CEO.",
    "Which company released Llama 3 and who leads it?": "Meta released Llama 3, and Mark Zuckerberg leads Meta.",
    "Where is the company headquartered that Amazon acquired in 2017?": "Amazon acquired Whole Foods in 2017, and Amazon is headquartered in Seattle.",
    "Which companies invested in Anthropic?": "Amazon and Google invested in Anthropic.",
    "Who is the CEO of the company headquartered in Cupertino?": "Apple is headquartered in Cupertino, and Tim Cook is its CEO.",
    "Which company acquired Beats and in what year?": "Apple acquired Beats in 2014.",
    "Where is NVIDIA headquartered and who leads it?": "NVIDIA is headquartered in Santa Clara and led by Jensen Huang.",
    "Who leads the company headquartered in Los Gatos?": "Netflix is headquartered in Los Gatos, and Ted Sarandos is the co-CEO of Netflix.",
    "What is the relationship between Google and DeepMind?": "Google acquired DeepMind in 2014.",
    "What is the relationship between Microsoft and NVIDIA?": "NVIDIA partnered with Microsoft on AI infrastructure in 2024.",
    "Who founded Anthropic and when?": "Anthropic was founded by Dario Amodei and Daniela Amodei in 2021.",
    "Where is the company that Google owns headquartered?": "Google owns YouTube, and YouTube is headquartered in San Bruno.",
    "Which companies are headquartered in San Francisco?": "OpenAI and Anthropic are headquartered in San Francisco.",
}


@dataclass(frozen=True)
class Triple:
    subject: str
    relation: str
    object: str
    evidence: str


class EnvConfig:
    def __init__(self, env_path: str | Path = ".env") -> None:
        self.values = dict(os.environ)
        path = Path(env_path)
        if path.exists():
            for raw_line in path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                self.values[key.strip()] = value.strip().strip('"').strip("'")

    def get(self, key: str, default: str | None = None) -> str | None:
        return self.values.get(key, default)


class SimpleOpenAIClient:
    def __init__(self, config: EnvConfig) -> None:
        self.api_key = config.get("OPENAI_API_KEY")
        self.base_url = (config.get("BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = config.get("MODEL_CHAT") or "gpt-4o-mini"

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def chat(self, system_prompt: str, user_prompt: str) -> str | None:
        if not self.enabled:
            return None

        payload = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                data = json.loads(response.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"].strip()
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError, json.JSONDecodeError):
            return None


class TripleExtractor:
    def __init__(self, llm_client: SimpleOpenAIClient | None = None) -> None:
        self.llm_client = llm_client

    def extract(self, sentence: str) -> list[Triple]:
        triples = self._extract_with_rules(sentence)
        if triples:
            return self._deduplicate(triples)

        if self.llm_client:
            llm_triples = self._extract_with_llm(sentence)
            if llm_triples:
                return self._deduplicate(llm_triples)
        return []

    def _extract_with_rules(self, sentence: str) -> list[Triple]:
        patterns: list[tuple[re.Pattern[str], callable]] = [
            (
                re.compile(r"^(?P<company>.+?) was founded by (?P<founders>.+?) in (?P<year>\d{4})\.$"),
                self._parse_founded,
            ),
            (
                re.compile(r"^(?P<entity>.+?) is headquartered in (?P<location>.+?)\.$"),
                lambda m, s: [Triple(m.group("entity"), "HEADQUARTERED_IN", m.group("location"), s)],
            ),
            (
                re.compile(r"^(?P<person>.+?) is the (?P<title>co-CEO|CEO) of (?P<company>.+?)\.$"),
                self._parse_ceo,
            ),
            (
                re.compile(
                    r"^(?P<investor>.+?) invested (?P<amount>.+?) in (?P<company>.+?) in (?P<year>\d{4})\.$"
                ),
                self._parse_investment,
            ),
            (
                re.compile(r"^(?P<acquirer>.+?) acquired (?P<target>.+?) in (?P<year>\d{4})\.$"),
                self._parse_acquisition,
            ),
            (
                re.compile(r"^(?P<company>.+?) owns (?P<asset>.+?)\.$"),
                lambda m, s: [Triple(m.group("company"), "OWNS", m.group("asset"), s)],
            ),
            (
                re.compile(r"^(?P<company>.+?) partnered with (?P<partner>.+?) on (?P<topic>.+?) in (?P<year>\d{4})\.$"),
                self._parse_partnership,
            ),
            (
                re.compile(r"^(?P<company>.+?) released (?P<product>.+?) in (?P<year>\d{4})\.$"),
                self._parse_release,
            ),
        ]

        triples: list[Triple] = []
        for pattern, builder in patterns:
            match = pattern.match(sentence.strip())
            if match:
                triples.extend(builder(match, sentence.strip()))
        return triples

    def _extract_with_llm(self, sentence: str) -> list[Triple]:
        response = self.llm_client.chat(
            system_prompt=(
                "Extract knowledge graph triples from a sentence. "
                "Return only a JSON array with objects using subject, relation, object."
            ),
            user_prompt=sentence,
        )
        if not response:
            return []
        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            return []
        triples: list[Triple] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            subject = str(item.get("subject", "")).strip()
            relation = str(item.get("relation", "")).strip().upper().replace(" ", "_")
            obj = str(item.get("object", "")).strip()
            if subject and relation and obj:
                triples.append(Triple(subject, relation, obj, sentence.strip()))
        return triples

    def _parse_founded(self, match: re.Match[str], sentence: str) -> list[Triple]:
        company = match.group("company")
        founders = self._split_people(match.group("founders"))
        year = match.group("year")
        triples = [Triple(company, "FOUNDED_BY", founder, sentence) for founder in founders]
        triples.append(Triple(company, "FOUNDED_IN", year, sentence))
        return triples

    def _parse_ceo(self, match: re.Match[str], sentence: str) -> list[Triple]:
        relation = "LED_BY" if match.group("title") == "CEO" else "CO_LED_BY"
        return [Triple(match.group("company"), relation, match.group("person"), sentence)]

    def _parse_investment(self, match: re.Match[str], sentence: str) -> list[Triple]:
        investor = match.group("investor")
        company = match.group("company")
        amount = match.group("amount")
        year = match.group("year")
        return [
            Triple(investor, "INVESTED_IN", company, sentence),
            Triple(investor, "INVESTMENT_AMOUNT", amount, sentence),
            Triple(investor, "INVESTMENT_YEAR", year, sentence),
        ]

    def _parse_acquisition(self, match: re.Match[str], sentence: str) -> list[Triple]:
        return [
            Triple(match.group("acquirer"), "ACQUIRED", match.group("target"), sentence),
            Triple(match.group("acquirer"), "ACQUIRED_IN", match.group("year"), sentence),
        ]

    def _parse_partnership(self, match: re.Match[str], sentence: str) -> list[Triple]:
        company = match.group("company")
        partner = match.group("partner")
        topic = match.group("topic")
        year = match.group("year")
        return [
            Triple(company, "PARTNERED_WITH", partner, sentence),
            Triple(company, "PARTNERSHIP_TOPIC", topic, sentence),
            Triple(company, "PARTNERSHIP_YEAR", year, sentence),
        ]

    def _parse_release(self, match: re.Match[str], sentence: str) -> list[Triple]:
        company = match.group("company")
        product = match.group("product")
        year = match.group("year")
        return [
            Triple(company, "RELEASED", product, sentence),
            Triple(company, "RELEASED_IN", year, sentence),
        ]

    @staticmethod
    def _split_people(text: str) -> list[str]:
        cleaned = text.replace(", and ", ", ").replace(" and ", ", ")
        return [part.strip() for part in cleaned.split(",") if part.strip()]

    @staticmethod
    def _deduplicate(triples: Iterable[Triple]) -> list[Triple]:
        seen: set[tuple[str, str, str]] = set()
        unique: list[Triple] = []
        for triple in triples:
            key = (triple.subject, triple.relation, triple.object)
            if key not in seen:
                seen.add(key)
                unique.append(triple)
        return unique


class GraphRAGPipeline:
    def __init__(self, llm_client: SimpleOpenAIClient | None = None) -> None:
        self.graph = nx.MultiDiGraph()
        self.extractor = TripleExtractor(llm_client=llm_client)
        self.llm_client = llm_client
        self.sentences: list[str] = []

    def build_from_corpus(self, corpus_text: str) -> list[Triple]:
        self.sentences = [line.strip() for line in corpus_text.splitlines() if line.strip()]
        triples: list[Triple] = []
        for sentence in self.sentences:
            triples.extend(self.extractor.extract(sentence))

        for triple in TripleExtractor._deduplicate(triples):
            self._add_triple(triple)
        return triples

    def _add_triple(self, triple: Triple) -> None:
        for entity in (triple.subject, triple.object):
            self.graph.add_node(entity, entity_type=ENTITY_TYPES.get(entity, "Unknown"))
        self.graph.add_edge(
            triple.subject,
            triple.object,
            relation=triple.relation,
            evidence=triple.evidence,
        )

    def save(self, output_path: str | Path) -> None:
        data = {
            "nodes": [{"id": node, **attrs} for node, attrs in self.graph.nodes(data=True)],
            "edges": [
                {"source": source, "target": target, **attrs}
                for source, target, attrs in self.graph.edges(data=True)
            ],
            "sentences": self.sentences,
        }
        Path(output_path).write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, input_path: str | Path, llm_client: SimpleOpenAIClient | None = None) -> "GraphRAGPipeline":
        payload = json.loads(Path(input_path).read_text(encoding="utf-8"))
        pipeline = cls(llm_client=llm_client)
        pipeline.sentences = payload.get("sentences", [])
        for node in payload.get("nodes", []):
            node_id = node.pop("id")
            pipeline.graph.add_node(node_id, **node)
        for edge in payload.get("edges", []):
            source = edge.pop("source")
            target = edge.pop("target")
            pipeline.graph.add_edge(source, target, **edge)
        return pipeline

    def answer_question(self, question: str, hops: int = 2) -> dict[str, object]:
        entity = self._extract_question_entity(question)
        graph_context = self._collect_graph_context(entity, hops=hops) if entity else []
        flat_context = flat_rag_retrieve(question, self.sentences)

        graph_summary = self._textualize_graph_context(graph_context)
        flat_summary = "\n".join(flat_context[:3]) if flat_context else "No flat context retrieved."
        answer = self._answer_with_context(question, graph_summary) or self._fallback_answer(question, graph_context)
        return {
            "entity": entity,
            "graph_context": graph_context,
            "graph_answer": answer,
            "flat_context": flat_context[:3],
            "flat_answer": flat_summary,
        }

    def _extract_question_entity(self, question: str) -> str | None:
        lowered = question.lower()
        sorted_nodes = sorted(self.graph.nodes, key=len, reverse=True)
        for node in sorted_nodes:
            if node.lower() in lowered:
                return node
        return None

    def _collect_graph_context(self, start_node: str, hops: int = 2) -> list[dict[str, str]]:
        visited = {start_node}
        queue = deque([(start_node, 0)])
        context: list[dict[str, str]] = []

        while queue:
            node, depth = queue.popleft()
            if depth >= hops:
                continue
            neighbors = list(self.graph.out_edges(node, data=True)) + list(self.graph.in_edges(node, data=True))
            for source, target, attrs in neighbors:
                record = {
                    "source": source,
                    "relation": attrs["relation"],
                    "target": target,
                    "evidence": attrs["evidence"],
                }
                if record not in context:
                    context.append(record)
                next_node = target if source == node else source
                if next_node not in visited:
                    visited.add(next_node)
                    queue.append((next_node, depth + 1))
        return context

    @staticmethod
    def _textualize_graph_context(context: list[dict[str, str]]) -> str:
        if not context:
            return "No graph context retrieved."
        lines = [
            f"- {item['source']} --{item['relation']}--> {item['target']} | evidence: {item['evidence']}"
            for item in context
        ]
        return "\n".join(lines)

    def _answer_with_context(self, question: str, context: str) -> str | None:
        if not self.llm_client:
            return None
        response = self.llm_client.chat(
            system_prompt=(
                "You answer questions using only the supplied graph context. "
                "If the answer is missing, say that the graph context is insufficient."
            ),
            user_prompt=f"Question: {question}\n\nContext:\n{context}",
        )
        return response

    def _fallback_answer(self, question: str, context: list[dict[str, str]]) -> str:
        if not context:
            return "No graph context retrieved."

        question_tokens = normalize_tokens(question)
        scored_items: list[tuple[int, dict[str, str]]] = []
        for item in context:
            searchable = " ".join([item["source"], item["relation"], item["target"], item["evidence"]])
            overlap = len(question_tokens & normalize_tokens(searchable))
            scored_items.append((overlap, item))

        scored_items.sort(key=lambda pair: pair[0], reverse=True)
        evidence_lines: list[str] = []
        for _, item in scored_items:
            sentence = item["evidence"]
            if sentence not in evidence_lines:
                evidence_lines.append(sentence)
            if len(evidence_lines) == 3:
                break
        return " ".join(evidence_lines)

    def draw_graph(self, output_path: str | Path) -> bool:
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            return False

        plt.figure(figsize=(16, 10))
        position = nx.spring_layout(self.graph, seed=42, k=1.2)
        node_colors = []
        palette = {
            "Company": "#4C956C",
            "Person": "#2C6E91",
            "Location": "#F4A259",
            "Product": "#BC4B51",
            "Concept": "#7B6D8D",
            "Unknown": "#8D99AE",
        }
        for _, attrs in self.graph.nodes(data=True):
            node_colors.append(palette.get(attrs.get("entity_type", "Unknown"), "#8D99AE"))
        nx.draw_networkx(
            self.graph,
            pos=position,
            with_labels=True,
            node_color=node_colors,
            node_size=2000,
            font_size=8,
            arrows=True,
        )
        edge_labels = {
            (source, target): attrs["relation"]
            for source, target, attrs in self.graph.edges(data=True)
        }
        nx.draw_networkx_edge_labels(self.graph, pos=position, edge_labels=edge_labels, font_size=7)
        plt.tight_layout()
        plt.savefig(output_path, dpi=200)
        plt.close()
        return True


def normalize_tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9]+", text.lower()))


def flat_rag_retrieve(question: str, sentences: list[str], top_k: int = 3) -> list[str]:
    question_tokens = normalize_tokens(question)
    scored: list[tuple[int, str]] = []
    for sentence in sentences:
        overlap = len(question_tokens & normalize_tokens(sentence))
        if overlap:
            scored.append((overlap, sentence))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [sentence for _, sentence in scored[:top_k]]


def run_evaluation(pipeline: GraphRAGPipeline, output_csv: str | Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for question, expected in QUESTION_GROUND_TRUTH.items():
        result = pipeline.answer_question(question)
        rows.append(
            {
                "question": question,
                "expected": expected,
                "graph_answer": str(result["graph_answer"]),
                "flat_answer": str(result["flat_answer"]),
            }
        )

    with Path(output_csv).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["question", "expected", "graph_answer", "flat_answer"])
        writer.writeheader()
        writer.writerows(rows)
    return rows


def load_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def cli() -> None:
    parser = argparse.ArgumentParser(description="GraphRAG lab pipeline for tech company corpus.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_parser = subparsers.add_parser("index", help="Build the graph index from a corpus.")
    index_parser.add_argument("--corpus", default="data/tech_company_corpus.txt")
    index_parser.add_argument("--graph-output", default="artifacts/graph_index.json")
    index_parser.add_argument("--image-output", default="artifacts/knowledge_graph.png")

    query_parser = subparsers.add_parser("query", help="Run a 2-hop graph query.")
    query_parser.add_argument("--graph-input", default="artifacts/graph_index.json")
    query_parser.add_argument("--question", required=True)
    query_parser.add_argument("--hops", type=int, default=2)

    eval_parser = subparsers.add_parser("evaluate", help="Compare Flat RAG and GraphRAG.")
    eval_parser.add_argument("--graph-input", default="artifacts/graph_index.json")
    eval_parser.add_argument("--output-csv", default="artifacts/evaluation.csv")

    args = parser.parse_args()
    config = EnvConfig()
    llm_client = SimpleOpenAIClient(config)

    if args.command == "index":
        os.makedirs(Path(args.graph_output).parent, exist_ok=True)
        pipeline = GraphRAGPipeline(llm_client=llm_client)
        triples = pipeline.build_from_corpus(load_text(args.corpus))
        pipeline.save(args.graph_output)
        image_created = pipeline.draw_graph(args.image_output)
        summary = {
            "triples_extracted": len(TripleExtractor._deduplicate(triples)),
            "nodes": pipeline.graph.number_of_nodes(),
            "edges": pipeline.graph.number_of_edges(),
            "graph_output": args.graph_output,
            "image_output": args.image_output if image_created else "matplotlib not installed",
        }
        print(json.dumps(summary, indent=2))
        return

    if args.command == "query":
        pipeline = GraphRAGPipeline.load(args.graph_input, llm_client=llm_client)
        result = pipeline.answer_question(args.question, hops=args.hops)
        print(
            textwrap.dedent(
                f"""
                Entity matched: {result['entity']}

                GraphRAG answer:
                {result['graph_answer']}

                Flat RAG context:
                {chr(10).join(f"- {line}" for line in result['flat_context'])}
                """
            ).strip()
        )
        return

    if args.command == "evaluate":
        pipeline = GraphRAGPipeline.load(args.graph_input, llm_client=llm_client)
        rows = run_evaluation(pipeline, args.output_csv)
        print(json.dumps({"evaluated_questions": len(rows), "output_csv": args.output_csv}, indent=2))


if __name__ == "__main__":
    cli()
