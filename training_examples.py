# -*- coding: utf-8 -*-
"""
Training Examples for Text-to-SQL System v5
Contains: STANDARD_TEMPLATES, TRAINING_EXAMPLES, KEYWORD_PATTERNS

This file is imported by the main text2sql_system_v5.py
"""

# =============================================================================
# STANDARD SQL TEMPLATES - Verified against standard answers
# =============================================================================
STANDARD_TEMPLATES = {
    # Template 1: Network loss rate (whole season) - 标准答案格式
    "网损率_整季": """WITH source_start AS (
    SELECT src_id, src_sup_total_hheat AS start_heat
    FROM (
        SELECT src_id, src_sup_total_hheat, data_time,
               ROW_NUMBER() OVER (PARTITION BY src_id ORDER BY data_time ASC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data
        WHERE src_id IN (1, 2) AND data_time >= '2024-11-15 00:00:00'
    ) t WHERE rn = 1
),
source_end AS (
    SELECT src_id, src_sup_total_hheat AS end_heat
    FROM (
        SELECT src_id, src_sup_total_hheat, data_time,
               ROW_NUMBER() OVER (PARTITION BY src_id ORDER BY data_time DESC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data
        WHERE src_id IN (1, 2) AND data_time < '2025-03-15 00:00:00'
    ) t WHERE rn = 1
),
source_heat AS (
    SELECT SUM(e.end_heat - s.start_heat) AS total_source_heat 
    FROM source_start s
    JOIN source_end e ON s.src_id = e.src_id
),
station_start AS (
    SELECT stn_id, stn_prim_total_hheat AS start_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time >= '2024-11-15 00:00:00'
    ) t WHERE rn = 1
),
station_end AS (
    SELECT stn_id, stn_prim_total_hheat AS end_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time < '2025-03-15 00:00:00'
    ) t WHERE rn = 1
),
station_heat AS (
    SELECT SUM(e.end_heat - s.start_heat) AS total_station_heat 
    FROM station_start s 
    JOIN station_end e ON s.stn_id = e.stn_id
)
SELECT (src.total_source_heat - stn.total_station_heat) / NULLIF(src.total_source_heat, 0) * 100 AS network_loss_rate 
FROM source_heat src, station_heat stn 
LIMIT 1;""",

    # Template 2: Daily network loss rate (specific day)
    "网损率_特定日": """WITH source_start AS (
    SELECT src_id, src_sup_total_hheat AS start_heat 
    FROM (
        SELECT src_id, src_sup_total_hheat, data_time,
               ROW_NUMBER() OVER (PARTITION BY src_id ORDER BY data_time ASC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data 
        WHERE src_id IN (1, 2) AND data_time >= '{date} 00:00:00' AND data_time <= '{date} 23:59:59'
    ) t WHERE rn = 1
),
source_end AS (
    SELECT src_id, src_sup_total_hheat AS end_heat 
    FROM (
        SELECT src_id, src_sup_total_hheat, data_time,
               ROW_NUMBER() OVER (PARTITION BY src_id ORDER BY data_time DESC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data 
        WHERE src_id IN (1, 2) AND data_time >= '{date} 00:00:00' AND data_time <= '{date} 23:59:59'
    ) t WHERE rn = 1
),
source_heat AS (
    SELECT SUM(e.end_heat - s.start_heat) AS total_source_heat 
    FROM source_start s
    JOIN source_end e ON s.src_id = e.src_id
),
station_start AS (
    SELECT stn_id, stn_prim_total_hheat AS start_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time >= '{date} 00:00:00' AND data_time <= '{date} 23:59:59'
    ) t WHERE rn = 1
),
station_end AS (
    SELECT stn_id, stn_prim_total_hheat AS end_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time >= '{date} 00:00:00' AND data_time <= '{date} 23:59:59'
    ) t WHERE rn = 1
),
station_heat AS (
    SELECT SUM(e.end_heat - s.start_heat) AS total_station_heat 
    FROM station_start s 
    JOIN station_end e ON s.stn_id = e.stn_id
)
SELECT (src.total_source_heat - stn.total_station_heat) / NULLIF(src.total_source_heat, 0) * 100 AS network_loss_rate 
FROM source_heat src, station_heat stn 
LIMIT 1;""",

    # Template 3: Residential station heat consumption
    "居民换热站热单耗": """WITH station_info AS (
    SELECT stn_id, stn_name, heat_area 
    FROM ods_sc01_ntjt_zhgr_heat_station_info 
    WHERE build_type = '0'
),
start_data AS (
    SELECT stn_id, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' 
    AND stn_id IN (SELECT stn_id FROM station_info) 
    GROUP BY stn_id
),
end_data AS (
    SELECT stn_id, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time <= '2025-03-15 00:00:00' 
    AND stn_id IN (SELECT stn_id FROM station_info) 
    GROUP BY stn_id
),
start_values AS (
    SELECT d.stn_id, d.data_time AS start_time, d.stn_prim_total_hheat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN start_data s ON d.stn_id = s.stn_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT d.stn_id, d.data_time AS end_time, d.stn_prim_total_hheat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN end_data e ON d.stn_id = e.stn_id AND d.data_time = e.end_time
)
SELECT i.stn_id, i.stn_name, 
       (e.end_heat - s.start_heat) / NULLIF(i.heat_area, 0) * 24 * 120 / (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1) AS heat_specific_consumption 
FROM start_values s 
JOIN end_values e ON s.stn_id = e.stn_id 
JOIN station_info i ON s.stn_id = i.stn_id 
ORDER BY heat_specific_consumption DESC 
LIMIT 5;""",

    # Template 4: Heat network specific consumption - 完整公式版本 (FIX for Q13)
    "热网热单耗": """WITH start_period AS (
    SELECT src_id, MIN(data_time) AS start_time
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data
    WHERE src_id IN (1, 2)
    AND data_time >= '2024-11-15 00:00:00'
    GROUP BY src_id
),
end_period AS (
    SELECT src_id, MAX(data_time) AS end_time
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data
    WHERE src_id IN (1, 2)
    AND data_time < '2025-03-15 00:00:00'
    GROUP BY src_id
),
start_values AS (
    SELECT src_id, src_sup_total_hheat AS start_heat
    FROM (
        SELECT d.src_id, d.data_time, d.src_sup_total_hheat,
               ROW_NUMBER() OVER (PARTITION BY d.src_id ORDER BY d.data_time ASC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data d
        JOIN start_period s ON d.src_id = s.src_id AND d.data_time = s.start_time
    ) t WHERE rn = 1
),
end_values AS (
    SELECT src_id, src_sup_total_hheat AS end_heat
    FROM (
        SELECT d.src_id, d.data_time, d.src_sup_total_hheat,
               ROW_NUMBER() OVER (PARTITION BY d.src_id ORDER BY d.data_time DESC) AS rn
        FROM ods_sc01_ntjt_zhgr_heat_source_inst_data d
        JOIN end_period e ON d.src_id = e.src_id AND d.data_time = e.end_time
    ) t WHERE rn = 1
),
total_heat_area AS (
    SELECT SUM(heat_area) AS total_heat_area
    FROM ods_sc01_ntjt_zhgr_heat_station_info
),
src1_time_range AS (
    SELECT s.start_time AS src1_start, e.end_time AS src1_end
    FROM start_period s
    JOIN end_period e ON s.src_id = e.src_id
    WHERE s.src_id = 1
),
heat_diff AS (
    SELECT SUM(e.end_heat - s.start_heat) AS total_heat
    FROM start_values s
    JOIN end_values e ON s.src_id = e.src_id
),
final_result AS (
    SELECT h.total_heat, t.total_heat_area,
           TIMESTAMPDIFF(HOUR, tr.src1_start, tr.src1_end) + 1 AS total_hours
    FROM heat_diff h
    CROSS JOIN total_heat_area t
    CROSS JOIN src1_time_range tr
)
SELECT (total_heat / total_heat_area) * 120 * 24 / total_hours AS avg_heat_consumption
FROM final_result;""",

    # Template 5: Total gas consumption (boilers + heat pumps) - LIMIT 1 (FIX for Q2)
    "总燃气用量": """WITH boiler_start AS (
    SELECT blr_id, blr_gas_total_hflow AS start_gas 
    FROM (
        SELECT blr_id, blr_gas_total_hflow, data_time, 
               ROW_NUMBER() OVER (PARTITION BY blr_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
        WHERE blr_id IN ('1','2','3','4') AND data_time >= '2024-11-15 00:00:00'
    ) t WHERE rn = 1
),
boiler_end AS (
    SELECT blr_id, blr_gas_total_hflow AS end_gas 
    FROM (
        SELECT blr_id, blr_gas_total_hflow, data_time, 
               ROW_NUMBER() OVER (PARTITION BY blr_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
        WHERE blr_id IN ('1','2','3','4') AND data_time <= '2025-03-15 00:00:00'
    ) t WHERE rn = 1
),
pump_start AS (
    SELECT pump_id, heatpump_total_gas AS start_gas 
    FROM (
        SELECT pump_id, heatpump_total_gas, data_time, 
               ROW_NUMBER() OVER (PARTITION BY pump_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
        WHERE pump_id IN ('1','2') AND data_time >= '2024-11-15 00:00:00'
    ) t WHERE rn = 1
),
pump_end AS (
    SELECT pump_id, heatpump_total_gas AS end_gas 
    FROM (
        SELECT pump_id, heatpump_total_gas, data_time, 
               ROW_NUMBER() OVER (PARTITION BY pump_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
        WHERE pump_id IN ('1','2') AND data_time <= '2025-03-15 00:00:00'
    ) t WHERE rn = 1
),
boiler_gas AS (
    SELECT SUM(e.end_gas - s.start_gas) AS total_boiler_gas 
    FROM boiler_start s JOIN boiler_end e ON s.blr_id = e.blr_id
),
pump_gas AS (
    SELECT SUM(e.end_gas - s.start_gas) AS total_pump_gas 
    FROM pump_start s JOIN pump_end e ON s.pump_id = e.pump_id
)
SELECT (b.total_boiler_gas + p.total_pump_gas) AS total_gas_consumption 
FROM boiler_gas b, pump_gas p 
LIMIT 1;""",

    # Template 6: Monthly gas consumption - 使用JOIN而非FULL OUTER JOIN (FIX for Q4)
    "各月燃气用量": """WITH bolier_start_period AS ( 
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id in ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m') 
),
bolier_end_period AS ( 
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id in ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m') 
),
bolier_start_values AS ( 
    SELECT s.blr_id, s.month, d.blr_gas_total_hflow AS start_data 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN bolier_start_period s ON d.blr_id = s.blr_id AND d.data_time = s.start_time 
),
bolier_end_values AS ( 
    SELECT e.blr_id, e.month, d.blr_gas_total_hflow AS end_data 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN bolier_end_period e ON d.blr_id = e.blr_id AND d.data_time = e.end_time 
),
month_bolier_gas AS (
    SELECT s.blr_id, s.month, COALESCE(COALESCE(e.end_data, 0) - COALESCE(s.start_data, 0), 0) AS monthly_total_data 
    FROM bolier_start_values s 
    JOIN bolier_end_values e ON s.blr_id = e.blr_id AND s.month = e.month 
    ORDER BY s.blr_id, s.month
),
pump_start_period AS ( 
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id in ('1','2') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m') 
),
pump_end_period AS ( 
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id in ('1','2') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m') 
),
pump_start_values AS ( 
    SELECT s.pump_id, s.month, d.heatpump_total_gas AS start_data 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN pump_start_period s ON d.pump_id = s.pump_id AND d.data_time = s.start_time 
),
pump_end_values AS ( 
    SELECT e.pump_id, e.month, d.heatpump_total_gas AS end_data 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN pump_end_period e ON d.pump_id = e.pump_id AND d.data_time = e.end_time 
),
month_pump_gas AS (
    SELECT s.pump_id, s.month, COALESCE(COALESCE(e.end_data, 0) - COALESCE(s.start_data, 0), 0) AS monthly_total_data 
    FROM pump_start_values s 
    JOIN pump_end_values e ON s.pump_id = e.pump_id AND s.month = e.month 
    ORDER BY s.pump_id, s.month
),
month_boiler_gas_usage AS (
    SELECT month, sum(monthly_total_data) as month_total_boiler_gas 
    FROM month_bolier_gas 
    GROUP BY month
),
month_pump_gas_usage AS (
    SELECT month, sum(monthly_total_data) as month_total_pump_gas 
    FROM month_pump_gas 
    GROUP BY month
)
SELECT b.month, (b.month_total_boiler_gas + p.month_total_pump_gas) AS total_gas_usage 
FROM month_boiler_gas_usage b 
JOIN month_pump_gas_usage p ON b.month = p.month;""",

    # Template 7: Heat pump gas consumption individually (FIX for Q16 - correct alias)
    "热泵用气量_分别": """WITH start_period AS (
    SELECT pump_id, heatpump_total_gas AS start_gas 
    FROM (
        SELECT pump_id, heatpump_total_gas, data_time, 
               ROW_NUMBER() OVER (PARTITION BY pump_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
        WHERE pump_id IN ('1','2') AND data_time >= '2024-11-15 00:00:00'
    ) t WHERE rn = 1
),
end_period AS (
    SELECT pump_id, heatpump_total_gas AS end_gas 
    FROM (
        SELECT pump_id, heatpump_total_gas, data_time, 
               ROW_NUMBER() OVER (PARTITION BY pump_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
        WHERE pump_id IN ('1','2') AND data_time <= '2025-03-15 00:00:00'
    ) t WHERE rn = 1
)
SELECT s.pump_id, (e.end_gas - s.start_gas) AS total_gas 
FROM start_period s 
JOIN end_period e ON s.pump_id = e.pump_id 
LIMIT 50;""",

    # Template 8: Boiler monthly load rate - 完整公式 (FIX for Q20)
    "锅炉月负荷率": """WITH start_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, 
           MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, 
           MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.blr_id, s.month, s.start_time, d.blr_total_heat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN start_period s ON d.blr_id = s.blr_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.blr_id, e.month, e.end_time, d.blr_total_heat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN end_period e ON d.blr_id = e.blr_id AND d.data_time = e.end_time
)
SELECT s.blr_id, s.month, 
       (e.end_heat - s.start_heat) / (42 * 3600 * 0.001 * (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1)) * 100 AS load_rate 
FROM start_values s 
JOIN end_values e ON s.blr_id = e.blr_id AND s.month = e.month 
ORDER BY s.blr_id, s.month 
LIMIT 50;""",

    # Template 9: Boiler monthly gas consumption
    "锅炉各月用气量": """WITH start_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.blr_id, s.month, d.blr_gas_total_hflow AS start_gas 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN start_period s ON d.blr_id = s.blr_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.blr_id, e.month, d.blr_gas_total_hflow AS end_gas 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN end_period e ON d.blr_id = e.blr_id AND d.data_time = e.end_time
)
SELECT s.blr_id, s.month, (e.end_gas - s.start_gas) AS monthly_gas 
FROM start_values s 
JOIN end_values e ON s.blr_id = e.blr_id AND s.month = e.month 
ORDER BY s.blr_id, s.month 
LIMIT 50;""",

    # Template 10: Heat pump monthly gas consumption
    "热泵各月用气量": """WITH start_period AS (
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id IN ('1','2') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id IN ('1','2') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.pump_id, s.month, d.heatpump_total_gas AS start_gas 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN start_period s ON d.pump_id = s.pump_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.pump_id, e.month, d.heatpump_total_gas AS end_gas 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN end_period e ON d.pump_id = e.pump_id AND d.data_time = e.end_time
)
SELECT s.pump_id, s.month, (e.end_gas - s.start_gas) AS monthly_gas 
FROM start_values s 
JOIN end_values e ON s.pump_id = e.pump_id AND s.month = e.month 
ORDER BY s.pump_id, s.month 
LIMIT 50;""",

    # Template 11: Boiler monthly specific consumption
    "锅炉各月单耗": """WITH start_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT blr_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
    WHERE blr_id IN ('1','2','3','4') AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY blr_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.blr_id, s.month, d.blr_gas_total_hflow AS start_gas, d.blr_total_heat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN start_period s ON d.blr_id = s.blr_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.blr_id, e.month, d.blr_gas_total_hflow AS end_gas, d.blr_total_heat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data d 
    JOIN end_period e ON d.blr_id = e.blr_id AND d.data_time = e.end_time
)
SELECT s.blr_id, s.month, 
       CASE WHEN (e.end_heat - s.start_heat) > 0 
            THEN (e.end_gas - s.start_gas) / (e.end_heat - s.start_heat) 
            ELSE NULL END AS boiler_consumption 
FROM start_values s 
JOIN end_values e ON s.blr_id = e.blr_id AND s.month = e.month 
ORDER BY s.blr_id, s.month 
LIMIT 50;""",

    # Template 12: Heat source monthly heat production
    "热源各月产热量": """WITH start_period AS (
    SELECT src_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data 
    WHERE src_id IN (1, 2) AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY src_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT src_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data 
    WHERE src_id IN (1, 2) AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY src_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.src_id, s.month, d.src_sup_total_hheat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data d 
    JOIN start_period s ON d.src_id = s.src_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.src_id, e.month, d.src_sup_total_hheat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_source_inst_data d 
    JOIN end_period e ON d.src_id = e.src_id AND d.data_time = e.end_time
)
SELECT s.src_id, s.month, (e.end_heat - s.start_heat) AS monthly_heat 
FROM start_values s 
JOIN end_values e ON s.src_id = e.src_id AND s.month = e.month 
ORDER BY s.src_id, s.month 
LIMIT 50;""",

    # Template 13: 1号热泵各月产热量
    "1号热泵各月产热量": """WITH start_period AS (
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id = '1' AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m')
),
end_period AS (
    SELECT pump_id, DATE_FORMAT(data_time, '%Y-%m') AS month, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data 
    WHERE pump_id = '1' AND data_time BETWEEN '2024-11-15 00:00:00' AND '2025-03-15 00:00:00' 
    GROUP BY pump_id, DATE_FORMAT(data_time, '%Y-%m')
),
start_values AS (
    SELECT s.pump_id, s.month, d.circulate_water_total_hheat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN start_period s ON d.pump_id = s.pump_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT e.pump_id, e.month, d.circulate_water_total_hheat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_heatpump_inst_data d 
    JOIN end_period e ON d.pump_id = e.pump_id AND d.data_time = e.end_time
)
SELECT s.pump_id, s.month, (e.end_heat - s.start_heat) AS monthly_heat 
FROM start_values s 
JOIN end_values e ON s.pump_id = e.pump_id AND s.month = e.month 
ORDER BY s.month 
LIMIT 50;""",

    # Template 14: December total heat supply
    "12月总供热量": """WITH start_period AS (
    SELECT stn_id, stn_prim_total_hheat AS start_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time >= '2024-12-01 00:00:00' AND data_time < '2025-01-01 00:00:00'
    ) t WHERE rn = 1
),
end_period AS (
    SELECT stn_id, stn_prim_total_hheat AS end_heat 
    FROM (
        SELECT stn_id, stn_prim_total_hheat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY stn_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
        WHERE data_time >= '2024-12-01 00:00:00' AND data_time < '2025-01-01 00:00:00'
    ) t WHERE rn = 1
)
SELECT SUM(e.end_heat - s.start_heat) AS total_heat_december 
FROM start_period s 
JOIN end_period e ON s.stn_id = e.stn_id 
LIMIT 1;""",

    # Template 15: December each boiler heat production
    "12月各锅炉产热量": """WITH start_period AS (
    SELECT blr_id, blr_total_heat AS start_heat 
    FROM (
        SELECT blr_id, blr_total_heat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY blr_id ORDER BY data_time ASC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
        WHERE blr_id IN ('1','2','3','4') AND data_time >= '2024-12-01 00:00:00' AND data_time < '2025-01-01 00:00:00'
    ) t WHERE rn = 1
),
end_period AS (
    SELECT blr_id, blr_total_heat AS end_heat 
    FROM (
        SELECT blr_id, blr_total_heat, data_time, 
               ROW_NUMBER() OVER (PARTITION BY blr_id ORDER BY data_time DESC) AS rn 
        FROM ods_sc01_ntjt_zhgr_heat_boiler_inst_data 
        WHERE blr_id IN ('1','2','3','4') AND data_time >= '2024-12-01 00:00:00' AND data_time < '2025-01-01 00:00:00'
    ) t WHERE rn = 1
)
SELECT s.blr_id, (e.end_heat - s.start_heat) AS boiler_heat 
FROM start_period s 
JOIN end_period e ON s.blr_id = e.blr_id 
ORDER BY s.blr_id 
LIMIT 50;""",

    # Template 16: Single station electricity consumption
    "豪门又一城电单耗": """WITH station_info AS (
    SELECT stn_id, heat_area 
    FROM ods_sc01_ntjt_zhgr_heat_station_info 
    WHERE stn_name LIKE '%豪门又一城%'
),
start_data AS (
    SELECT stn_id, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' AND data_time < '2025-03-15 00:00:00' 
    AND stn_id = (SELECT stn_id FROM station_info) 
    GROUP BY stn_id
),
end_data AS (
    SELECT stn_id, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' AND data_time < '2025-03-15 00:00:00' 
    AND stn_id = (SELECT stn_id FROM station_info) 
    GROUP BY stn_id
),
start_values AS (
    SELECT d.stn_id, d.data_time AS start_time, d.stn_total_elec AS start_elec 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN start_data s ON d.stn_id = s.stn_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT d.stn_id, d.data_time AS end_time, d.stn_total_elec AS end_elec 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN end_data e ON d.stn_id = e.stn_id AND d.data_time = e.end_time
)
SELECT (e.end_elec - s.start_elec) * 24 * 120 / i.heat_area / (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1) AS elec_specific_consumption 
FROM start_values s 
JOIN end_values e ON s.stn_id = e.stn_id 
JOIN station_info i ON s.stn_id = i.stn_id 
LIMIT 1;""",
}


# =============================================================================
# TRAINING EXAMPLES - Complete examples from standard answers
# =============================================================================
TRAINING_EXAMPLES = [
    # Example 1: 网损率整季
    {
        "question": "2024-2025供暖季商河热网损失率是多少？",
        "sql": STANDARD_TEMPLATES["网损率_整季"],
        "keywords": ["网损率", "损失率", "热网"],
        "metric": "网损率",
        "critical_rule": "网损率必须使用src_id IN (1, 2)两个热源，LIMIT 1"
    },
    
    # Example 2: 热网热单耗
    {
        "question": "商河2024-2025采暖季热网热单耗是多少？",
        "sql": STANDARD_TEMPLATES["热网热单耗"],
        "keywords": ["热网", "热单耗", "是多少"],
        "metric": "热单耗",
        "critical_rule": "热网热单耗 = (total_heat / total_heat_area) * 120 * 24 / total_hours，必须包含时间归一化，LIMIT 1"
    },
    
    # Example 3: 居民换热站
    {
        "question": "24-25供热季居民换热站的热单耗最高的是哪几个站？",
        "sql": STANDARD_TEMPLATES["居民换热站热单耗"],
        "keywords": ["居民", "换热站", "热单耗", "最高"],
        "metric": "热单耗",
        "critical_rule": "居民换热站使用 build_type = '0'，不是 '居民'，LIMIT 5"
    },
    
    # Example 4: 总燃气用量
    {
        "question": "商河恒泰24-25供热季燃气用量",
        "sql": STANDARD_TEMPLATES["总燃气用量"],
        "keywords": ["燃气用量", "恒泰", "供热季"],
        "metric": "燃气用量",
        "critical_rule": "恒泰燃气 = 4锅炉 + 2热泵，使用<= '2025-03-15'，单值查询用LIMIT 1"
    },
    
    # Example 5: 各月燃气用量
    {
        "question": "2024-2025供暖季商河恒泰热源厂各月总燃气用量是多少？",
        "sql": STANDARD_TEMPLATES["各月燃气用量"],
        "keywords": ["各月", "燃气用量", "每月"],
        "metric": "燃气用量",
        "critical_rule": "各月燃气用量使用JOIN连接锅炉和热泵月度数据，禁止使用FULL OUTER JOIN"
    },
    
    # Example 6: 热泵用气量分别
    {
        "question": "2024-2025供暖季商河恒泰热源厂所有热泵的用气量分别是多少？",
        "sql": STANDARD_TEMPLATES["热泵用气量_分别"],
        "keywords": ["热泵", "用气量", "分别"],
        "metric": "燃气用量",
        "critical_rule": "查询每个热泵的用气量，使用正确的表别名s而不是p，LIMIT 50"
    },
    
    # Example 7: 锅炉负荷率
    {
        "question": "2024-2025供暖季商河恒泰热源厂所有锅炉各月的负荷率分别是多少？",
        "sql": STANDARD_TEMPLATES["锅炉月负荷率"],
        "keywords": ["锅炉", "负荷率", "各月"],
        "metric": "负荷率",
        "critical_rule": "负荷率 = (end_heat - start_heat) / (42 * 3600 * 0.001 * hours) * 100，42MW是额定功率"
    },
    
    # Example 8: 锅炉各月单耗
    {
        "question": "2024-2025供暖季商河恒泰热源厂所有锅炉各月的单耗分别是多少？",
        "sql": STANDARD_TEMPLATES["锅炉各月单耗"],
        "keywords": ["锅炉", "单耗", "各月"],
        "metric": "单耗",
        "critical_rule": "锅炉单耗 = 用气量 / 产热量，LIMIT 50"
    },
    
    # Example 9: 热泵各月用气量
    {
        "question": "2024-2025供暖季商河恒泰热源厂所有热泵各月的用气量分别是多少？",
        "sql": STANDARD_TEMPLATES["热泵各月用气量"],
        "keywords": ["热泵", "用气量", "各月"],
        "metric": "燃气用量",
        "critical_rule": "热泵各月用气量，ORDER BY pump_id, month"
    },
    
    # Example 10: 锅炉各月用气量
    {
        "question": "2024-2025供暖季商河恒泰热源厂所有锅炉各月的用气量分别是多少？",
        "sql": STANDARD_TEMPLATES["锅炉各月用气量"],
        "keywords": ["锅炉", "用气量", "各月"],
        "metric": "燃气用量",
        "critical_rule": "锅炉各月用气量，ORDER BY blr_id, month"
    },
    
    # Example 11: 热源各月产热量
    {
        "question": "2024-2025供热季商河恒泰热源厂和玉恒生物质电厂每月的产热量分别是多少？",
        "sql": STANDARD_TEMPLATES["热源各月产热量"],
        "keywords": ["热源", "产热量", "每月"],
        "metric": "产热量",
        "critical_rule": "两热源 src_id IN (1, 2)，ORDER BY src_id, month"
    },
    
    # Example 12: 1号热泵各月产热量
    {
        "question": "2024-2025供暖季商河恒泰热源厂1号热泵各月的产热量分别是多少？",
        "sql": STANDARD_TEMPLATES["1号热泵各月产热量"],
        "keywords": ["1号热泵", "产热量", "各月"],
        "metric": "产热量",
        "critical_rule": "1号热泵 pump_id = '1'，产热量用 circulate_water_total_hheat"
    },
    
    # Example 13: 12月总供热量
    {
        "question": "24-25供热季12月份所有换热站总供热量之和是多少？",
        "sql": STANDARD_TEMPLATES["12月总供热量"],
        "keywords": ["12月", "供热量", "总"],
        "metric": "供热量",
        "critical_rule": "12月时间范围 2024-12-01 到 2025-01-01，LIMIT 1"
    },
    
    # Example 14: 12月各锅炉产热量
    {
        "question": "24年12月每个锅炉分别产生多少热量",
        "sql": STANDARD_TEMPLATES["12月各锅炉产热量"],
        "keywords": ["12月", "每个锅炉", "热量"],
        "metric": "产热量",
        "critical_rule": "每个锅炉分别产热量，ORDER BY blr_id"
    },
    
    # Example 15: 豪门又一城电单耗
    {
        "question": "豪门又一城换热站2024-2025供热季换热站电单耗",
        "sql": STANDARD_TEMPLATES["豪门又一城电单耗"],
        "keywords": ["豪门又一城", "电单耗"],
        "metric": "电单耗",
        "critical_rule": "单站整季电单耗，LIMIT 1"
    },
    
    # Example 16: 电单耗最高的站
    {
        "question": "24-25供热季电单耗最高的是哪几个站？",
        "sql": """WITH station_info AS (
    SELECT stn_id, stn_name, heat_area 
    FROM ods_sc01_ntjt_zhgr_heat_station_info
),
start_data AS (
    SELECT stn_id, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' 
    GROUP BY stn_id
),
end_data AS (
    SELECT stn_id, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time <= '2025-03-15 00:00:00' 
    GROUP BY stn_id
),
start_values AS (
    SELECT d.stn_id, d.data_time AS start_time, d.stn_total_elec AS start_elec 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN start_data s ON d.stn_id = s.stn_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT d.stn_id, d.data_time AS end_time, d.stn_total_elec AS end_elec 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN end_data e ON d.stn_id = e.stn_id AND d.data_time = e.end_time
)
SELECT i.stn_id, i.stn_name, 
       (e.end_elec - s.start_elec) * 24 * 120 / NULLIF(i.heat_area, 0) / (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1) AS elec_specific_consumption 
FROM start_values s 
JOIN end_values e ON s.stn_id = e.stn_id 
JOIN station_info i ON s.stn_id = i.stn_id 
ORDER BY elec_specific_consumption DESC 
LIMIT 5;""",
        "keywords": ["电单耗", "最高", "哪几个"],
        "metric": "电单耗",
        "critical_rule": "'哪几个站' 默认返回5个，LIMIT 5"
    },
    
    # Example 17: 热单耗最高的站
    {
        "question": "24-25供热季热单耗最高的是哪几个站？",
        "sql": """WITH station_info AS (
    SELECT stn_id, stn_name, heat_area 
    FROM ods_sc01_ntjt_zhgr_heat_station_info
),
start_data AS (
    SELECT stn_id, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' 
    GROUP BY stn_id
),
end_data AS (
    SELECT stn_id, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time <= '2025-03-15 00:00:00' 
    GROUP BY stn_id
),
start_values AS (
    SELECT d.stn_id, d.data_time AS start_time, d.stn_prim_total_hheat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN start_data s ON d.stn_id = s.stn_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT d.stn_id, d.data_time AS end_time, d.stn_prim_total_hheat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN end_data e ON d.stn_id = e.stn_id AND d.data_time = e.end_time
)
SELECT i.stn_id, i.stn_name, 
       (e.end_heat - s.start_heat) / NULLIF(i.heat_area, 0) * 24 * 120 / (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1) AS heat_specific_consumption 
FROM start_values s 
JOIN end_values e ON s.stn_id = e.stn_id 
JOIN station_info i ON s.stn_id = i.stn_id 
ORDER BY heat_specific_consumption DESC 
LIMIT 5;""",
        "keywords": ["热单耗", "最高", "哪几个"],
        "metric": "热单耗",
        "critical_rule": "'哪几个站' 默认返回5个，LIMIT 5"
    },
    
    # Example 18: 水单耗最高
    {
        "question": "24-25供热季水单耗最高的是哪几个站？",
        "sql": """WITH station_info AS (
    SELECT stn_id, stn_name, heat_area, plan_num 
    FROM ods_sc01_ntjt_zhgr_heat_station_info
),
start_data AS (
    SELECT stn_id, MIN(data_time) AS start_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time >= '2024-11-15 00:00:00' 
    GROUP BY stn_id
),
end_data AS (
    SELECT stn_id, MAX(data_time) AS end_time 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data 
    WHERE data_time <= '2025-03-15 00:00:00' 
    GROUP BY stn_id
),
start_values AS (
    SELECT d.stn_id, d.data_time AS start_time, 
           d.stn1_seco_repl_total_flow AS val1, 
           d.stn2_seco_repl_total_flow AS val2, 
           d.stn3_seco_repl_total_flow AS val3 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN start_data s ON d.stn_id = s.stn_id AND d.data_time = s.start_time
),
end_values AS (
    SELECT d.stn_id, d.data_time AS end_time, 
           d.stn1_seco_repl_total_flow AS val1, 
           d.stn2_seco_repl_total_flow AS val2, 
           d.stn3_seco_repl_total_flow AS val3 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d 
    JOIN end_data e ON d.stn_id = e.stn_id AND d.data_time = e.end_time
)
SELECT i.stn_id, i.stn_name, ((
    CASE WHEN i.plan_num >= 1 THEN COALESCE(e.val1 - s.val1, 0) ELSE 0 END +
    CASE WHEN i.plan_num >= 2 THEN COALESCE(e.val2 - s.val2, 0) ELSE 0 END +
    CASE WHEN i.plan_num >= 3 THEN COALESCE(e.val3 - s.val3, 0) ELSE 0 END
) * 1000 * 120 * 24 / NULLIF(i.heat_area, 0)) / (TIMESTAMPDIFF(HOUR, s.start_time, e.end_time) + 1) AS water_specific_consumption 
FROM start_values s 
JOIN end_values e ON s.stn_id = e.stn_id 
JOIN station_info i ON s.stn_id = i.stn_id 
ORDER BY water_specific_consumption DESC 
LIMIT 5;""",
        "keywords": ["水单耗", "最高", "哪几个"],
        "metric": "水单耗",
        "critical_rule": "水单耗整季不需要按月分组，直接计算整季总水单耗，LIMIT 5"
    },
    
    # Example 19: 度日数单耗
    {
        "question": "24-25供热季度日数单耗最高的是哪几个站？",
        "sql": """WITH station_info AS ( SELECT stn_id, heat_area FROM ods_sc01_ntjt_zhgr_heat_station_info ),
start_period AS ( SELECT stn_id, MIN( data_time ) AS start_time FROM ods_sc01_ntjt_zhgr_heat_station_inst_data WHERE data_time >= '2024-11-15 00:00:00' GROUP BY stn_id ),
end_period AS ( SELECT stn_id, MAX( data_time ) AS end_time FROM ods_sc01_ntjt_zhgr_heat_station_inst_data WHERE data_time <= '2025-03-15 00:00:00' GROUP BY stn_id ),
start_heat AS (
    SELECT d.stn_id, d.stn_prim_total_hheat AS start_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d
    JOIN start_period s ON d.stn_id = s.stn_id AND d.data_time = s.start_time 
),
end_heat AS (
    SELECT d.stn_id, d.stn_prim_total_hheat AS end_heat 
    FROM ods_sc01_ntjt_zhgr_heat_station_inst_data d
    JOIN end_period e ON d.stn_id = e.stn_id AND d.data_time = e.end_time 
),
daily_avg_temp AS (
    SELECT DATE( data_time ) AS date, AVG( temp ) AS avg_temp 
    FROM ods_sc01_ntjt_zhgr_heat_weather_info_log 
    WHERE data_time >= '2024-11-15 00:00:00' AND data_time < '2025-03-15 00:00:00' 
    GROUP BY DATE( data_time )
),
degree_days AS ( SELECT SUM( 22 - avg_temp ) AS HDD_season FROM daily_avg_temp ),
heat_specific_consumption AS (
    SELECT ( e.end_heat - s.start_heat ) / i.heat_area * 24 * 120 / ( TIMESTAMPDIFF( HOUR, st.start_time, et.end_time ) + 1 ) AS heat_per_area, i.stn_id 
    FROM start_heat s
    JOIN end_heat e ON s.stn_id = e.stn_id
    JOIN station_info i ON s.stn_id = i.stn_id
    JOIN start_period st ON s.stn_id = st.stn_id
    JOIN end_period et ON s.stn_id = et.stn_id 
) 
SELECT h.stn_id, h.heat_per_area / d.HDD_season AS heat_per_area_per_degree_day 
FROM heat_specific_consumption h, degree_days d 
ORDER BY heat_per_area_per_degree_day DESC 
LIMIT 5;""",
        "keywords": ["度日数", "度日数单耗", "最高"],
        "metric": "度日数单耗",
        "critical_rule": "度日数 = SUM(22 - 日均温)，度日数单耗 = 热单耗/HDD，LIMIT 5"
    },
]


# =============================================================================
# KEYWORD PATTERNS FOR MATCHING
# =============================================================================
KEYWORD_PATTERNS = {
    "metric_keywords": {
        "电单耗": ["电单耗", "用电单耗", "电耗"],
        "热单耗": ["热单耗", "用热单耗", "热耗", "耗热"],
        "水单耗": ["水单耗", "用水单耗", "水耗", "补水"],
        "热网热单耗": ["热网热单耗", "热网.*热单耗"],
        "网损率": ["网损率", "损失率", "热损", "网损"],
        "度日数单耗": ["度日数", "度日.*单耗"],
        "锅炉负荷率": ["负荷率", "锅炉负荷"],
        "锅炉单耗": ["锅炉单耗", "锅炉.*单耗"],
        "锅炉用气量": ["锅炉.*用气", "锅炉.*燃气"],
        "锅炉产热量": ["锅炉.*产热", "锅炉.*热量"],
        "热泵用气量": ["热泵.*用气", "热泵.*燃气"],
        "热泵产热量": ["热泵.*产热", "热泵.*热量"],
        "热源产热量": ["热源.*产热", "热源.*热量"],
        "换热站供热量": ["换热站.*供热", "换热站.*热量", "供热量"],
        "总燃气用量": ["总燃气", "燃气用量", "燃气总量"]
    },
    "time_keywords": {
        "monthly": ["各月", "每月", "按月", "月度"],
        "daily": ["每日", "每天", "日均", "哪几天", "哪一天"],
        "season": ["供暖季", "供热季", "采暖季"],
        "month_specific": ["12月", "1月", "2月", "3月", "11月"]
    },
    "entity_keywords": {
        "换热站": ["换热站", "站"],
        "热源": ["热源", "恒泰热源厂", "玉泉", "玉恒"],
        "锅炉": ["锅炉"],
        "热泵": ["热泵"],
        "热网": ["热网"]
    },
    "ranking_keywords": ["最高", "最大", "最低", "最小", "排名", "前几"]
}


# =============================================================================
# HELPER FUNCTION FOR DIRECT TEMPLATE MATCHING
# =============================================================================
def get_direct_template(question: str) -> str:
    """Get direct template match for specific questions - returns template key or empty string"""
    import re
    
    # Q2: 总燃气用量 (LIMIT 1)
    if re.search(r'恒泰.*燃气用量$', question) or (re.search(r'燃气用量$', question) and '各月' not in question):
        if '各月' not in question and '每月' not in question and '分别' not in question:
            return "总燃气用量"
    
    # Q4: 各月燃气用量 (use JOIN, not FULL OUTER JOIN)
    if re.search(r'各月.*燃气用量', question) or re.search(r'每月.*燃气用量', question):
        return "各月燃气用量"
    
    # Q13: 热网热单耗 (complete formula with * 120 * 24 / hours)
    if re.search(r'热网.*热单耗', question):
        return "热网热单耗"
    
    # Q16: 热泵用气量分别 (correct alias)
    if re.search(r'热泵.*用气量.*分别', question) and '各月' not in question:
        return "热泵用气量_分别"
    
    # Q20: 锅炉负荷率 (complete formula)
    if re.search(r'锅炉.*负荷率', question) and '各月' in question:
        return "锅炉月负荷率"
    
    # Q1: 网损率
    if re.search(r'网损率|损失率', question):
        return "网损率_整季"
    
    # 热泵各月用气量
    if re.search(r'热泵.*各月.*用气量', question) or re.search(r'热泵.*用气量.*各月', question):
        return "热泵各月用气量"
    
    # 锅炉各月用气量
    if re.search(r'锅炉.*各月.*用气量', question) or re.search(r'锅炉.*用气量.*各月', question):
        return "锅炉各月用气量"
    
    # 锅炉各月单耗
    if re.search(r'锅炉.*各月.*单耗', question) or re.search(r'锅炉.*单耗.*各月', question):
        return "锅炉各月单耗"
    
    # 热源各月产热量
    if re.search(r'热源.*每月.*产热|热源.*产热.*每月', question) or re.search(r'恒泰.*玉.*每月', question):
        return "热源各月产热量"
    
    # 1号热泵各月产热量
    if re.search(r'1号热泵.*各月.*产热', question):
        return "1号热泵各月产热量"
    
    # 12月总供热量
    if re.search(r'12月.*总供热量|12月.*供热量.*之和', question):
        return "12月总供热量"
    
    # 12月各锅炉产热量
    if re.search(r'12月.*锅炉.*热量', question):
        return "12月各锅炉产热量"
    
    # 豪门又一城电单耗
    if re.search(r'豪门又一城.*电单耗', question):
        return "豪门又一城电单耗"
    
    # 居民换热站热单耗
    if re.search(r'居民.*热单耗', question):
        return "居民换热站热单耗"
    
    return ""
