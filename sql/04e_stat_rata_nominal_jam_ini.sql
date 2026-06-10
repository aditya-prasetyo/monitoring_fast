-- Stat: Rata-rata Nominal Keseluruhan BIC pada Jam Berjalan
DECLARE @START_TIME   VARCHAR(5) = '02:00'  -- adjustable: format HH:MM
DECLARE @START_HOUR   INT        = CAST(LEFT(@START_TIME, 2) AS INT)

SELECT
    AVG(CUR_AMOUNT)  AS [Rata-rata Nominal Jam Ini],
    COUNT(*)         AS [Jumlah BIC Aktif]
FROM (
    SELECT BANK_OFI AS BIC, SUM(AMOUNT) AS CUR_AMOUNT
    FROM dbo.T_TRN_LOG_DAILY
    WHERE CAST(LOG_TIME AS INT) = @START_HOUR
      AND BANK_OFI IS NOT NULL
    GROUP BY BANK_OFI
) x



