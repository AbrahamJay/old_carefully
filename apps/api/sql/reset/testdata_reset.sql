-- 清空业务与成员数据，用于重新导入测试数据（保留：管理员账号、services 服务目录、alembic_version）
--
-- ⚠️ 不可恢复。执行顺序：
--   1) 本文件（清空业务/成员/站点，保留 admin 与 services）
--   2) python scripts/apply_sql.py    # 重建 3 社区 + 10 家属 + 9 员工 + 20 老人
--   3) 管理员站点归属：UPDATE users SET station_id = 1 WHERE role = 'admin' AND station_id IS NULL;
--
-- 与 reset/reset_all.sql 的区别：那个会 DROP 整个 schema（连管理员一起没了），
-- 本文件只清数据，适合「保留后台入口、重置测试数据」的场景。
--
-- 执行方式（本机已开 SSH 隧道，任选其一）：
--   psql "postgresql://socialoldcare:@127.0.0.1:5432/socialoldcare" -f sql/reset/testdata_reset.sql
--   或用 python 一次性执行：
--   @'
--   from app.db import engine
--   sql = open('sql/reset/testdata_reset.sql', encoding='utf-8').read()
--   with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as conn:
--       conn.exec_driver_sql(sql)
--   '@ | uv run python -

BEGIN;

-- 订单及其级联子表（reviews / payments / service_records / order_assignments / admin_tasks / uploaded_files）
TRUNCATE TABLE reviews, payments, service_records, order_assignments, admin_tasks, orders
    RESTART IDENTITY CASCADE;

-- 通知 / Agent 审计 / 操作日志 / 文件元数据 / 知情同意
TRUNCATE TABLE notifications, agent_actions, audit_logs, uploaded_files, consents
    RESTART IDENTITY CASCADE;

-- 老人与绑定、员工档案与请假、供应商
TRUNCATE TABLE family_bindings, elders, staff_leaves, staff_profiles, suppliers
    RESTART IDENTITY CASCADE;

-- 成员账号：保留管理员，其余（家属/员工）全删
DELETE FROM users WHERE role <> 'admin';

-- 站点：先解除管理员归属（外键），再清空，并把自增序列重置为 1
UPDATE users SET station_id = NULL WHERE station_id IS NOT NULL;
DELETE FROM stations;
ALTER SEQUENCE stations_id_seq RESTART WITH 1;

COMMIT;
