from langchain_core.tools import tool

from services.pdf_service import search_pdf


@tool
def rag_tool(query: str, thread_id: str) -> dict:
    """
    Search PDFs, screenshots, and Word documents uploaded in this conversation.

    Always provide the current thread_id.
    Use this tool when the user asks about uploaded documents.
    """

    try:
        results = search_pdf(query, thread_id)

        if not results:
            return {
                "message": "No relevant information found."
            }

        return {
            "query": query,
            "sources": results
        }

    except Exception as error:
        return {
            "error": str(error)
        }