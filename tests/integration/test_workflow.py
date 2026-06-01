from receiptflow.graph.workflow import create_workflow
from receiptflow.graph.state import ReceiptState
from sqlmodel import Session, select

from receiptflow.db.models import Receipt


def test_workflow_happy_path(in_memory_db):
    workflow = create_workflow()

    initial_state = ReceiptState(
        input_data={
            "input_type": "text",
            "user_id": "test_user",
            "source": "cli",
        },
        raw_text="Mock Receipt\nItem 1 50.00\nItem 2 50.00\nTotal 100.00",
    )

    result = workflow.invoke(initial_state)

    assert result["input_type"] == "text"
    assert result["is_receipt"] is True
    assert result["json_valid"] is True
    assert result["is_total_matched"] is True
    assert "final_result" in result
    assert result.get("receipt_id") is not None

    import receiptflow.db.database as database_module

    with Session(database_module.engine) as session:
        receipts = session.exec(select(Receipt)).all()
        assert len(receipts) == 1
        assert receipts[0].status == "processed"
