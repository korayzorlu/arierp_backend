SELECT TOP 999999999
--SELECT TOP 100
    TradeAccountCode AS TradeAccountCode,
    lt.CRMCode
FROM
    LedgerAccount (NOLOCK)
    LEFT JOIN (
        SELECT
            AccountCode AS AccountCodeTransaction,
            AmountType,
            SUM(AmountLocal) AS AmountLocal,
            SUM(AmountLocal * AmountType) AS AmountLocalD,
            SUM(AmountLocal * (1 - AmountType)) AS AmountLocalC,
            SUM(AmountCurrency) AS AmountCurrency,
            SUM(AmountCurrency * AmountType) AS AmountCurrencyD,
            SUM(AmountCurrency * (1 - AmountType)) AS AmountCurrencyC,
            Dimension3 AS CRMCode
        FROM
            LedgerTransaction (NOLOCK)
        WHERE
            IsDummy = 0
            AND IsReverse + IsReverted >= 0
            AND IsAccrual >= 0
            AND TransactionDate >= CONVERT(DATETIME, '2025-1-1', 102)
            AND TransactionDate <= CONVERT(DATETIME, CONVERT(VARCHAR(10), GETDATE(), 102), 102)
            AND VoucherType IN (
                1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,
                35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,0
            )
            -- AND AccountCode >= '392'
            -- AND AccountCode <= '393999'
        GROUP BY
            AccountCode,
            AmountType,
            Dimension3
    ) lt ON AccountCodeTransaction = LedgerAccount.AccountCode
WHERE
    ISNULL(MZ110UFAccountCode, '') = ''
    -- AND LedgerAccount.Dimension8 = '55379'
    -- AND CRMCode = '1269'
    -- AND LedgerAccount.AccountCode >= '392'
    -- AND LedgerAccount.AccountCode <= '393999'
    -- AND (LedgerAccount.AccountCode LIKE '392.99.2.00%' OR LedgerAccount.AccountCode LIKE '393.99.2.01%')
GROUP BY
    LedgerAccount.AccountId,
    LedgerAccount.AccountCode,
    LedgerAccount.AccountName,
    AccountType,
    LedgerAccount.AccountCurrencyCode,
    CRMCode,
    TradeAccountCode,
    LedgerAccount.Dimension8
HAVING
    SUM(AmountLocal) <> 0
ORDER BY
    AccountName