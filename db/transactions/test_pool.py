from db.transactions import sandbox


def test_reuse_within_one_schema():
    with sandbox() as db:
        with db.begin() as c:
            pid = c.exec_driver_sql("SELECT pg_backend_pid()").scalar_one()
            c.exec_driver_sql("SET LOCAL application_name='temporary-test'")
            with db.begin() as other:
                assert (
                    other.exec_driver_sql("SELECT pg_backend_pid()").scalar_one() != pid
                )
        with db.begin() as c:
            assert (
                c.exec_driver_sql("SHOW application_name").scalar_one()
                != "temporary-test"
            )
            first = c.exec_driver_sql("SELECT pg_backend_pid()").scalar_one()
        with db.begin() as c:
            assert c.exec_driver_sql("SELECT pg_backend_pid()").scalar_one() == first
