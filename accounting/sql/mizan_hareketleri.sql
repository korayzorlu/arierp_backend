SELECT TransactionId,
    LedgerPeriod,
    TransactionText,
    AccountCode,
    AmountType,
    AmountLocal,
    AmountCurrency,
    TransactionDate,
    UserCodeCreated
FROM
    LedgerTransaction (NOLOCK)
WHERE
    TransactionDate >= DATEADD(YEAR, -1, CAST(GETDATE() AS date))
-- WHERE
--    AccountCode = '981.58.01.67814.01'
-- ORDER BY
--     TransactionDate DESC,
--     TransactionId DESC