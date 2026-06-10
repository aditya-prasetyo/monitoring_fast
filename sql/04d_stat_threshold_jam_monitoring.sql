-- Stat: Threshold Aktif & Jam Monitoring
SELECT
    1.0                                                              AS [Threshold % Kenaikan],
    (SELECT MAX(CAST(LOG_TIME AS INT)) FROM dbo.T_TRN_LOG_DAILY)    AS [Jam Monitoring (INT)],
    RIGHT('0' + CAST(
        (SELECT MAX(CAST(LOG_TIME AS INT)) FROM dbo.T_TRN_LOG_DAILY)
    AS VARCHAR), 2) + ':00'                                          AS [Jam Monitoring]


