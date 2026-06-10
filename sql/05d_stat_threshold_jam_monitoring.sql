-- Stat: Threshold Aktif & Jam Monitoring U258
SELECT
    20.0                                                                     AS [Threshold % Kenaikan],
    (SELECT MAX(CAST(LOG_TIME AS INT)) FROM dbo.T_TRN_LOG_DAILY
     WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL)             AS [Jam (INT)],
    RIGHT('0' + CAST(
        (SELECT MAX(CAST(LOG_TIME AS INT)) FROM dbo.T_TRN_LOG_DAILY
         WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL)
    AS VARCHAR), 2) + ':00'                                                  AS [Jam Monitoring]


