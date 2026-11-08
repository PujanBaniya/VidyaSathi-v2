
import unittest
from unittest.mock import patch

import backend.app.agent.graph as graph_module


def fake_analyze_query(state):
    return {"query": state["query"]}


def fake_retrieve(state):
    return {
        "retrieved_documents": [],
        "reranked_documents": [],
        "relevant_documents": [],
    }


def fake_check_evidence(state):
    return {
        "evidence_sufficient": True,
    }


def make_fake_generator(attempts):
    def fake_generate(state):
        attempts.append(state.get("answer_retry_count", 0))

        if len(attempts) == 1:
            answer = "Unsupported claim."
        else:
            answer = "An answer supported by the context."

        return {
            "answer": answer,
            "decision": "VERIFY_ANSWER",
        }

    return fake_generate


def fake_verify(state):
    if state["answer"] == "An answer supported by the context.":
        return {
            "answer_supported": True,
            "verification_reason": "Supported by test context.",
            "decision": "ANSWER_VERIFIED",
        }

    if state.get("answer_retry_count", 0) < 2:
        return {
            "answer_supported": False,
            "verification_reason": "Unsupported claim.",
            "decision": "REGENERATE_ANSWER",
        }

    return {
        "answer_supported": False,
        "verification_reason": "Retry limit reached.",
        "decision": "VERIFICATION_FAILED",
    }


def fake_regenerate(state):
    next_count = state.get("answer_retry_count", 0) + 1

    return {
        "answer_retry_count": next_count,
        "decision": "REGENERATING_ANSWER",
    }


class TestAgentRetryFlow(unittest.TestCase):

    def run_with_fake_nodes(self, generator):
        with (
            patch.object(
                graph_module, "query_analyzer_node", fake_analyze_query
            ),
            patch.object(
                graph_module, "retrieve_and_rerank_node", fake_retrieve
            ),
            patch.object(
                graph_module, "check_evidence_node", fake_check_evidence
            ),
            patch.object(
                graph_module, "generate_answer_node", generator
            ),
            patch.object(
                graph_module, "verify_answer_node", fake_verify
            ),
            patch.object(
                graph_module, "regenerate_answer_node", fake_regenerate
            ),
        ):
            app = graph_module.build_agent_graph()
            return app.invoke({
                "query": "What is RPC?",
                "retry_count": 0,
                "answer_retry_count": 0,
            })

    def test_regeneration_then_success(self):
        attempts = []
        result = self.run_with_fake_nodes(
            make_fake_generator(attempts)
        )

        self.assertEqual(result["decision"], "ANSWER_VERIFIED")
        self.assertTrue(result["answer_supported"])
        self.assertEqual(len(attempts), 2)
        self.assertEqual(result["answer_retry_count"], 1)

    def test_stops_after_retry_limit(self):
        attempts = []

        def always_unsupported(state):
            attempts.append(state.get("answer_retry_count", 0))
            return {
                "answer": "Unsupported claim.",
                "decision": "VERIFY_ANSWER",
            }

        result = self.run_with_fake_nodes(always_unsupported)

        self.assertEqual(result["decision"], "VERIFICATION_FAILED")
        self.assertFalse(result["answer_supported"])
        self.assertEqual(len(attempts), 3)
        self.assertEqual(result["answer_retry_count"], 2)


if __name__ == "__main__":
    unittest.main()
