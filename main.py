from fastmcp import FastMCP
from database import db

# Create MCP server
mcp = FastMCP("LeaveManager")

@mcp.tool()
def check_leave_balance(employee_id: int) -> str:
    """Check leave balances for an employee"""
    cursor = db.get_cursor(dict_cursor=True)
    
    cursor.execute("""
        SELECT name, casual_leaves, sick_leaves, earned_leaves 
        FROM employees 
        WHERE employee_id = %s
    """, (employee_id,))
    
    result = cursor.fetchone()
    cursor.close()
    
    if not result:
        return f"Employee ID {employee_id} not found."
    
    return (f"Employee: {result['name']}\n"
            f"Casual Leaves: {result['casual_leaves']}\n"
            f"Sick Leaves: {result['sick_leaves']}\n"
            f"Earned Leaves: {result['earned_leaves']}")

@mcp.tool()
def apply_leave(employee_id: int, leave_type: str, days: int) -> str:
    """Apply for leave. leave_type can be: casual, sick, or earned"""
    
    # Validate leave type
    valid_types = ['casual', 'sick', 'earned']
    if leave_type.lower() not in valid_types:
        return f"Invalid leave type. Use: {', '.join(valid_types)}"
    
    leave_column = f"{leave_type.lower()}_leaves"
    cursor = db.get_cursor()
    
    try:
        # Check current balance
        cursor.execute(f"""
            SELECT {leave_column}, name 
            FROM employees 
            WHERE employee_id = %s
        """, (employee_id,))
        
        result = cursor.fetchone()
        if not result:
            return f"Employee ID {employee_id} not found."
        
        current_balance, name = result
        
        if current_balance < days:
            cursor.close()
            return f"Insufficient {leave_type} leave balance. Available: {current_balance}, Requested: {days}"
        
        # Deduct leave
        cursor.execute(f"""
            UPDATE employees 
            SET {leave_column} = {leave_column} - %s 
            WHERE employee_id = %s
        """, (days, employee_id))
        
        db.commit()
        cursor.close()
        
        new_balance = current_balance - days
        return f"Leave applied successfully for {name}. {days} {leave_type} leave(s) deducted. Remaining: {new_balance}"
        
    except Exception as e:
        db.rollback()
        cursor.close()
        return f"Error applying leave: {str(e)}"

@mcp.tool()
def add_employee(name: str, casual: int = 12, sick: int = 12, earned: int = 21) -> str:
    """Add a new employee with default leave allocations"""
    cursor = db.get_cursor()
    
    try:
        cursor.execute("""
            INSERT INTO employees (name, casual_leaves, sick_leaves, earned_leaves) 
            VALUES (%s, %s, %s, %s)
            RETURNING employee_id
        """, (name, casual, sick, earned))
        
        employee_id = cursor.fetchone()[0]
        db.commit()
        cursor.close()
        
        return f"Employee {name} added with ID: {employee_id}. Leaves allocated - Casual: {casual}, Sick: {sick}, Earned: {earned}"
        
    except Exception as e:
        db.rollback()
        cursor.close()
        return f"Error adding employee: {str(e)}"

if __name__ == "__main__":
    mcp.run()