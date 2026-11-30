-- 家属（10 位）与工作人员（9 位）账号基础数据
--
-- 依赖：01_stations.sql（station_id 引用 1~3）
-- 幂等：users 按 phone 判重，staff_profiles 按 user_id 判重，可反复执行
-- 登录方式：家属与工作人员统一初始密码 123456（argon2id 哈希在文件末的 UPDATE 里，仅用于测试数据）；
--           管理员密码由 scripts/create_admin.py 单独管理。
-- 账号规划（测试用）：
--   家属 10 位：17352686001 ~ 17352686010，每人关联 2 位老人（见 03_elders.sql）
--   员工 9 位：17352686011 ~ 17352686019，社区 1 五人、社区 2 两人、社区 3 两人
-- 手机号说明：虚构号段，不指向真实用户，接入短信前请勿用于生产触达。

-- ---------------------------------------------------------------- 家属 10 位
-- 密码不在这里写：文件末统一 UPDATE 一次性给家属与工作人员补初始密码。
INSERT INTO users (openid, phone, name, role, password_hash, status, station_id, created_at, updated_at)
SELECT NULL, v.phone, v.name, 'customer', NULL, 'active', v.station_id, now(), now()
FROM (VALUES
    ('17352686001', '王秀兰', 1),
    ('17352686002', '李建国', 1),
    ('17352686003', '张丽华', 1),
    ('17352686004', '刘志强', 1),
    ('17352686005', '陈美玲', 2),
    ('17352686006', '杨海燕', 2),
    ('17352686007', '周文斌', 2),
    ('17352686008', '黄小琴', 3),
    ('17352686009', '赵国庆', 3),
    ('17352686010', '吴春梅', 3)
) AS v(phone, name, station_id)
WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.phone = v.phone)
ORDER BY v.phone;

-- ------------------------------------------------------------ 工作人员 9 位
INSERT INTO users (openid, phone, name, role, password_hash, status, station_id, created_at, updated_at)
SELECT NULL, v.phone, v.name, 'staff', NULL, 'active', v.station_id, now(), now()
FROM (VALUES
    ('17352686011', '王桂芳', 1),
    ('17352686012', '李秀珍', 1),
    ('17352686013', '陈玉梅', 1),
    ('17352686014', '周建平', 1),
    ('17352686015', '谭志强', 1),
    ('17352686016', '张翠兰', 2),
    ('17352686017', '刘红梅', 2),
    ('17352686018', '杨建新', 3),
    ('17352686019', '周小英', 3)
) AS v(phone, name, station_id)
WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.phone = v.phone)
ORDER BY v.phone;

-- ------------------------------------------- 家属与工作人员：统一初始密码 123456
-- argon2id 哈希写成固定值，所有测试账号复用同一串（避免把 97 字符重复 20+ 次）；
-- 只补空值，不覆盖以后改过的密码；管理员（role=admin）不在此列，其密码由 create_admin.py 管理；
-- 需要换密码时重新生成哈希替换。
UPDATE users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$uFInYaDb2W7hszr/mwz7cw$QBNTNIFiaJdNolnW46YDLVLmX9QEwQJR+QjSFARkbPc',
    updated_at = now()
WHERE role IN ('customer', 'staff') AND password_hash IS NULL;

-- ------------------------------------------------------- 工作人员档案（技能/评分）
INSERT INTO staff_profiles (user_id, supplier_id, skills, rating, status)
SELECT u.id, NULL, v.skills::jsonb, v.rating, 'active'
FROM (VALUES
    ('17352686011', '["保洁","陪诊","代办"]',            4.9),
    ('17352686012', '["陪诊","用药提醒","代办"]',        4.7),
    ('17352686013', '["保洁","适老化评估"]',             4.5),
    ('17352686014', '["水电维修","适老化改造"]',         4.8),
    ('17352686015', '["陪诊","代办","助浴"]',            4.6),
    ('17352686016', '["保洁","助浴","用药提醒"]',        4.4),
    ('17352686017', '["陪诊","代办"]',                   4.8),
    ('17352686018', '["保洁","适老化评估","助餐"]',      4.6),
    ('17352686019', '["陪诊","用药提醒","助餐"]',        4.5)
) AS v(phone, skills, rating)
JOIN users u ON u.phone = v.phone
WHERE NOT EXISTS (SELECT 1 FROM staff_profiles sp WHERE sp.user_id = u.id);
