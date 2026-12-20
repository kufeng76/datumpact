const recording = {
  "sql": "SELECT COUNT(*) AS overdue_count\nFROM project_daily\nWHERE snapshot_date = :day\n  AND dept_id = :dept\n  AND status = 'ACTIVE'\n  AND planned_end_date < :day",
  "cases": {
    "D06": {
      "dept": "D06",
      "raw": 0,
      "expected": 0,
      "received": 0,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "OK",
        "stage": "output",
        "data": {
          "overdue_count": 0
        }
      }
    },
    "missing": {
      "dept": "D06",
      "raw": 0,
      "expected": null,
      "received": 0,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "NOT_READY",
        "stage": "manifest"
      }
    },
    "restore": {
      "dept": "D06",
      "raw": 0,
      "expected": 0,
      "received": 0,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "OK",
        "stage": "output",
        "data": {
          "overdue_count": 0
        }
      }
    },
    "D04": {
      "dept": "D04",
      "raw": 0,
      "expected": null,
      "received": 0,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "NOT_READY",
        "stage": "manifest"
      }
    },
    "D03": {
      "dept": "D03",
      "raw": 1,
      "expected": 2,
      "received": 1,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "CHECK_FAILED",
        "stage": "quality",
        "rule": "reconcile"
      }
    },
    "D01": {
      "dept": "D01",
      "raw": 2,
      "expected": 5,
      "received": 5,
      "response": {
        "product": "project.overdue_count",
        "version": "1.0.0",
        "status": "OK",
        "stage": "output",
        "data": {
          "overdue_count": 2
        }
      }
    }
  }
};
