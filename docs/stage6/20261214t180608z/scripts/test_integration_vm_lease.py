"""Cloud-free tests of integration lease identity and state controls."""
import unittest
from unittest.mock import Mock

from integration_vm_lease import INSTANCE_ID, NAME, ensure_identity, shutdown_step


class LeaseTests(unittest.TestCase):
    def test_wrong_identity_refuses_mutation(self):
        worker = Mock()
        with self.assertRaises(ValueError):
            shutdown_step(lambda: ensure_identity({"id": "wrong", "name": NAME}), worker, "old")
        worker.assert_not_called()

    def test_terminal_and_same_boot_no_stop(self):
        worker = Mock()
        for phase, boot, expected in (
            ("TERMINATED", "new", "TERMINATED"),
            ("RUNNING", "old", "WAITING_FOR_NEW_BOOT"),
            ("STOPPING", "new", "WAITING_FOR_TRANSITION"),
        ):
            cloud = {"name": NAME, "id": INSTANCE_ID, "lastStartTimestamp": boot, "status": phase}
            self.assertEqual(shutdown_step(lambda: ensure_identity(cloud), worker, "old"), expected)
        worker.assert_not_called()

    def test_new_boot_requests_stop(self):
        worker = Mock()
        cloud = {"name": NAME, "id": INSTANCE_ID, "lastStartTimestamp": "new", "status": "RUNNING"}
        self.assertEqual(shutdown_step(lambda: ensure_identity(cloud), worker, "old"), "STOP_REQUESTED")
        worker.assert_called_once()


if __name__ == "__main__":
    unittest.main()
