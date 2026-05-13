-- Create demo database
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'DemoDB')
    CREATE DATABASE DemoDB;
GO

USE DemoDB;
GO

-- Create tables without indexes to force scans
IF OBJECT_ID('dbo.Orders', 'U') IS NULL
CREATE TABLE dbo.Orders (
    OrderID     INT IDENTITY PRIMARY KEY,
    CustomerID  INT,
    ProductID   INT,
    Quantity    INT,
    OrderDate   DATETIME DEFAULT GETDATE(),
    Status      VARCHAR(20),
    Notes       VARCHAR(500)
);

IF OBJECT_ID('dbo.Products', 'U') IS NULL
CREATE TABLE dbo.Products (
    ProductID   INT IDENTITY PRIMARY KEY,
    Name        VARCHAR(100),
    Price       DECIMAL(10,2),
    Stock       INT,
    Category    VARCHAR(50)
);

IF OBJECT_ID('dbo.Customers', 'U') IS NULL
CREATE TABLE dbo.Customers (
    CustomerID  INT IDENTITY PRIMARY KEY,
    Name        VARCHAR(100),
    Email       VARCHAR(100),
    Region      VARCHAR(50),
    JoinDate    DATETIME DEFAULT GETDATE()
);
GO

-- Insert bulk data to make queries expensive
INSERT INTO dbo.Products (Name, Price, Stock, Category)
SELECT TOP 1000
    'Product_' + CAST(ROW_NUMBER() OVER (ORDER BY a.object_id) AS VARCHAR),
    ROUND(RAND(CHECKSUM(NEWID())) * 500 + 10, 2),
    CAST(RAND(CHECKSUM(NEWID())) * 1000 AS INT),
    CASE CAST(RAND(CHECKSUM(NEWID())) * 5 AS INT)
        WHEN 0 THEN 'Electronics' WHEN 1 THEN 'Clothing'
        WHEN 2 THEN 'Food' WHEN 3 THEN 'Books' ELSE 'Other' END
FROM sys.all_objects a CROSS JOIN sys.all_objects b;

INSERT INTO dbo.Customers (Name, Email, Region, JoinDate)
SELECT TOP 500
    'Customer_' + CAST(ROW_NUMBER() OVER (ORDER BY a.object_id) AS VARCHAR),
    'user' + CAST(ROW_NUMBER() OVER (ORDER BY a.object_id) AS VARCHAR) + '@demo.com',
    CASE CAST(RAND(CHECKSUM(NEWID())) * 4 AS INT)
        WHEN 0 THEN 'North' WHEN 1 THEN 'South'
        WHEN 2 THEN 'East' ELSE 'West' END,
    DATEADD(DAY, -CAST(RAND(CHECKSUM(NEWID())) * 365 AS INT), GETDATE())
FROM sys.all_objects a CROSS JOIN sys.all_objects b;

INSERT INTO dbo.Orders (CustomerID, ProductID, Quantity, Status, Notes)
SELECT TOP 50000
    CAST(RAND(CHECKSUM(NEWID())) * 500 + 1 AS INT),
    CAST(RAND(CHECKSUM(NEWID())) * 1000 + 1 AS INT),
    CAST(RAND(CHECKSUM(NEWID())) * 10 + 1 AS INT),
    CASE CAST(RAND(CHECKSUM(NEWID())) * 3 AS INT)
        WHEN 0 THEN 'Pending' WHEN 1 THEN 'Shipped' ELSE 'Delivered' END,
    REPLICATE('X', 400)  -- fat rows to increase I/O
FROM sys.all_objects a CROSS JOIN sys.all_objects b;
GO

-- Run expensive queries to populate sys.dm_exec_query_stats with high elapsed times

-- Query 1: Full table scan with no index (high logical reads)
SELECT o.OrderID, c.Name, p.Name, o.Quantity, o.Status
FROM dbo.Orders o
JOIN dbo.Customers c ON o.CustomerID = c.CustomerID
JOIN dbo.Products p ON o.ProductID = p.ProductID
WHERE o.Status = 'Pending' AND p.Category = 'Electronics'
ORDER BY o.OrderDate DESC;
GO

-- Query 2: Repeated aggregation scan
SELECT c.Region, COUNT(*) AS total_orders, SUM(o.Quantity * p.Price) AS revenue
FROM dbo.Orders o
JOIN dbo.Customers c ON o.CustomerID = c.CustomerID
JOIN dbo.Products p ON o.ProductID = p.ProductID
GROUP BY c.Region
ORDER BY revenue DESC;
GO

-- Query 3: Cartesian-like expensive query
SELECT TOP 100 o1.OrderID, o2.OrderID AS RelatedOrder
FROM dbo.Orders o1
CROSS JOIN dbo.Orders o2
WHERE o1.CustomerID = o2.CustomerID AND o1.OrderID <> o2.OrderID
AND o1.Status = 'Pending';
GO

-- Run each query multiple times to spike stats
DECLARE @i INT = 0;
WHILE @i < 5
BEGIN
    SELECT COUNT(*) FROM dbo.Orders o
    JOIN dbo.Customers c ON o.CustomerID = c.CustomerID
    JOIN dbo.Products p ON o.ProductID = p.ProductID
    WHERE p.Price > 100 AND o.Quantity > 5;

    SELECT o.Status, AVG(p.Price) as avg_price, MAX(o.Quantity) as max_qty
    FROM dbo.Orders o JOIN dbo.Products p ON o.ProductID = p.ProductID
    GROUP BY o.Status;

    SET @i = @i + 1;
END;
GO

PRINT 'Demo data and anomaly simulation complete!';
GO
