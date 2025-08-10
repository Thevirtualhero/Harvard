import streamlit as st
import mysql.connector
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from mysql.connector import Error
import requests
import time

# Your database configuration
DB_CONFIG = {
    "host": "gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
    "port": 4000,
    "user": "37ETFJKaU3MvVhJ.root",
    "password": "zWpLjMveS3CATCaj",
    "database": "harvard_project"
}

API_KEY = '181ce993-9ca5-4559-9adf-fe962591ba7c'
BASE_URL = 'https://api.harvardartmuseums.org'

# Page configuration
st.set_page_config(
    page_title="Harvard Artifacts Collection ETL",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Main title
st.title("🏛️ Harvard's Artifacts Collection: ETL & Analytics Platform")
st.markdown("**Interactive platform for exploring Harvard Art Museums collection**")

# Database connection - FIXED: Removed @st.cache_resource
def get_db_connection():
    """Create a fresh database connection each time"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        st.error(f"Database connection failed: {e}")
        return None

# Database connection with retry logic
def get_db_connection_with_retry(max_retries=3):
    """Create database connection with retry logic"""
    for attempt in range(max_retries):
        try:
            connection = mysql.connector.connect(**DB_CONFIG)
            # Test the connection
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return connection
        except Error as e:
            if attempt < max_retries - 1:
                st.warning(f"Connection attempt {attempt + 1} failed, retrying...")
                time.sleep(1)
            else:
                st.error(f"Database connection failed after {max_retries} attempts: {e}")
                return None
    return None

# Get classifications - Cache only the data, not connections
@st.cache_data
def get_large_classifications():
    classifications_url = f"{BASE_URL}/classification"
    params = {"apikey": API_KEY, "size": 100}
    try:
        response = requests.get(classifications_url, params=params)
        data = response.json()
        return [r['name'] for r in data.get('records', []) if r.get('objectcount', 0) > 2500]
    except:
        return ["Paintings", "Sculptures", "Drawings", "Prints", "Vessels", "Accessories (non-art)"]

# Navigation
st.sidebar.title("🏛️ Navigation")
page = st.sidebar.selectbox(
    "Choose a section:",
    ["🏠 Dashboard", "📥 Data Collection", "🔍 SQL Analytics", "📊 Visualizations"]
)

# FIXED Dashboard page with proper connection management
if page == "🏠 Dashboard":
    st.header("📊 Collection Overview")
    
    try:
        col1, col2, col3, col4 = st.columns(4)
        
        # Each metric gets its own connection to avoid reuse issues
        with col1:
            conn1 = get_db_connection_with_retry()
            if conn1:
                try:
                    total_artifacts = pd.read_sql_query(
                        "SELECT COUNT(*) as count FROM artifact_metadata", conn1
                    ).iloc[0]['count']
                    st.metric("Total Artifacts", f"{total_artifacts:,}")
                except Exception as e:
                    st.metric("Total Artifacts", "Error")
                    st.error(f"Query failed: {e}")
                finally:
                    if conn1:
                        conn1.close()
            else:
                st.metric("Total Artifacts", "Connection Failed")
        
        with col2:
            conn2 = get_db_connection_with_retry()
            if conn2:
                try:
                    unique_cultures = pd.read_sql_query(
                        "SELECT COUNT(DISTINCT culture) as count FROM artifact_metadata WHERE culture IS NOT NULL", conn2
                    ).iloc[0]['count']
                    st.metric("Unique Cultures", unique_cultures)
                except Exception as e:
                    st.metric("Unique Cultures", "Error")
                    st.error(f"Query failed: {e}")
                finally:
                    if conn2:
                        conn2.close()
            else:
                st.metric("Unique Cultures", "Connection Failed")
        
        with col3:
            conn3 = get_db_connection_with_retry()
            if conn3:
                try:
                    total_colors = pd.read_sql_query(
                        "SELECT COUNT(*) as count FROM artifact_colors", conn3
                    ).iloc[0]['count']
                    st.metric("Color Records", f"{total_colors:,}")
                except Exception as e:
                    st.metric("Color Records", "Error")
                    st.error(f"Query failed: {e}")
                finally:
                    if conn3:
                        conn3.close()
            else:
                st.metric("Color Records", "Connection Failed")
        
        with col4:
            conn4 = get_db_connection_with_retry()
            if conn4:
                try:
                    avg_rank = pd.read_sql_query(
                        "SELECT AVG(`rank`) as avg_rank FROM artifact_media WHERE `rank` IS NOT NULL", conn4
                    ).iloc[0]['avg_rank']
                    st.metric("Average Rank", f"{avg_rank:.1f}" if avg_rank else "N/A")
                except Exception as e:
                    st.metric("Average Rank", "Error")
                    st.error(f"Query failed: {e}")
                finally:
                    if conn4:
                        conn4.close()
            else:
                st.metric("Average Rank", "Connection Failed")
        
        # Department distribution chart
        st.subheader("📈 Collection by Department")
        conn5 = get_db_connection_with_retry()
        if conn5:
            try:
                dept_data = pd.read_sql_query("""
                    SELECT department, COUNT(*) as count 
                    FROM artifact_metadata 
                    WHERE department IS NOT NULL 
                    GROUP BY department 
                    ORDER BY count DESC LIMIT 10
                """, conn5)
                
                if not dept_data.empty:
                    fig = px.bar(dept_data, x='department', y='count', 
                                title='Top 10 Departments by Artifact Count')
                    fig.update_xaxes(tickangle=45)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No department data available")
            except Exception as e:
                st.error(f"Chart query failed: {e}")
            finally:
                if conn5:
                    conn5.close()
        else:
            st.error("Could not connect to database for chart")
            
    except Exception as e:
        st.error(f"Dashboard error: {e}")

# ENHANCED Data Collection page with ALL 3 TABLES PREVIEW
elif page == "📥 Data Collection":
    st.header("📥 Data Collection & Management")
    
    # Classification selection
    classifications = get_large_classifications()
    selected_classification = st.selectbox("Select Classification:", classifications)
    
    st.info(f"Selected: **{selected_classification}** (Target: 2500+ records)")
    
    # Action buttons with improved error handling
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Check Current Count", type="primary"):
            conn = get_db_connection_with_retry()
            if conn:
                try:
                    with st.spinner("Checking record count..."):
                        current_count = pd.read_sql_query(
                            f"SELECT COUNT(*) as count FROM artifact_metadata WHERE classification = '{selected_classification}'", 
                            conn
                        ).iloc[0]['count']
                        st.success(f"Current records for **{selected_classification}**: {current_count:,}")
                except Exception as e:
                    st.error(f"Count query failed: {e}")
                finally:
                    if conn:
                        conn.close()
            else:
                st.error("Could not connect to database")
    
    with col2:
        if st.button("👁️ Preview Data"):
            conn = get_db_connection_with_retry()
            if conn:
                try:
                    with st.spinner("Loading preview data from all tables..."):
                        # Query to get artifact IDs for the selected classification
                        artifact_ids_query = f"""
                        SELECT id FROM artifact_metadata 
                        WHERE classification = '{selected_classification}' 
                        LIMIT 10
                        """
                        artifact_ids_df = pd.read_sql_query(artifact_ids_query, conn)
                        
                        if not artifact_ids_df.empty:
                            artifact_ids = artifact_ids_df['id'].tolist()
                            ids_str = ','.join(map(str, artifact_ids))
                            
                            st.success(f"🎯 **Preview Data for {selected_classification}** - Showing all 3 tables")
                            
                            # Create tabs for each table
                            tab1, tab2, tab3 = st.tabs([
                                "🏺 Artifact Metadata", 
                                "🖼️ Artifact Media", 
                                "🎨 Artifact Colors"
                            ])
                            
                            # TAB 1: artifact_metadata
                            with tab1:
                                st.subheader("🏺 Table 1: artifact_metadata")
                                st.info("General metadata about each artifact (12 columns)")
                                
                                metadata_query = f"""
                                SELECT id, title, culture, period, century, medium, 
                                       dimensions, description, department, classification, 
                                       accessionyear, accessionmethod 
                                FROM artifact_metadata 
                                WHERE classification = '{selected_classification}' 
                                LIMIT 10
                                """
                                metadata_df = pd.read_sql_query(metadata_query, conn)
                                
                                if not metadata_df.empty:
                                    st.dataframe(metadata_df, use_container_width=True)
                                    
                                    # Show column info
                                    with st.expander("📊 Column Details"):
                                        col_info = []
                                        for col in metadata_df.columns:
                                            non_null = metadata_df[col].notna().sum()
                                            col_info.append({
                                                "Column": col,
                                                "Non-Null Values": f"{non_null}/{len(metadata_df)}",
                                                "Data Type": str(metadata_df[col].dtype)
                                            })
                                        st.table(pd.DataFrame(col_info))
                                else:
                                    st.warning("No metadata records found")
                            
                            # TAB 2: artifact_media
                            with tab2:
                                st.subheader("🖼️ Table 2: artifact_media")
                                st.info("Visual and interactive media + additional metadata (7 columns)")
                                
                                media_query = f"""
                                SELECT objectid, imagecount, mediacount, colorcount, 
                                       `rank`, datebegin, dateend 
                                FROM artifact_media 
                                WHERE objectid IN ({ids_str})
                                """
                                media_df = pd.read_sql_query(media_query, conn)
                                
                                if not media_df.empty:
                                    st.dataframe(media_df, use_container_width=True)
                                    
                                    # Show statistics
                                    with st.expander("📈 Media Statistics"):
                                        col1, col2, col3 = st.columns(3)
                                        with col1:
                                            avg_images = media_df['imagecount'].mean()
                                            st.metric("Avg Images", f"{avg_images:.1f}")
                                        with col2:
                                            avg_media = media_df['mediacount'].mean()
                                            st.metric("Avg Media", f"{avg_media:.1f}")
                                        with col3:
                                            avg_colors = media_df['colorcount'].mean()
                                            st.metric("Avg Colors", f"{avg_colors:.1f}")
                                else:
                                    st.warning("No media records found for these artifacts")
                            
                            # TAB 3: artifact_colors
                            with tab3:
                                st.subheader("🎨 Table 3: artifact_colors")
                                st.info("Color details extracted from the JSON structure (6 columns)")
                                
                                colors_query = f"""
                                SELECT objectid, color, spectrum, hue, percent, css3 
                                FROM artifact_colors 
                                WHERE objectid IN ({ids_str})
                                ORDER BY objectid, percent DESC
                                LIMIT 50
                                """
                                colors_df = pd.read_sql_query(colors_query, conn)
                                
                                if not colors_df.empty:
                                    st.dataframe(colors_df, use_container_width=True)
                                    
                                    # Show color statistics
                                    with st.expander("🌈 Color Analysis"):
                                        unique_hues = colors_df['hue'].nunique()
                                        most_common_hue = colors_df['hue'].mode().iloc[0] if not colors_df['hue'].mode().empty else "N/A"
                                        avg_coverage = colors_df['percent'].mean() * 100
                                        
                                        col1, col2, col3 = st.columns(3)
                                        with col1:
                                            st.metric("Unique Hues", unique_hues)
                                        with col2:
                                            st.metric("Most Common Hue", most_common_hue)
                                        with col3:
                                            st.metric("Avg Coverage %", f"{avg_coverage:.1f}%")
                                        
                                        # Color distribution chart
                                        if not colors_df.empty:
                                            hue_counts = colors_df['hue'].value_counts().head(10)
                                            fig = px.bar(x=hue_counts.index, y=hue_counts.values,
                                                        title="Color Hue Distribution")
                                            fig.update_xaxes(title="Hue")
                                            fig.update_yaxes(title="Count")
                                            st.plotly_chart(fig, use_container_width=True)
                                else:
                                    st.warning("No color records found for these artifacts")
                            
                            # Summary section
                            st.subheader("📊 Three-Table Summary")
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("🏺 Metadata Records", len(metadata_df) if not metadata_df.empty else 0)
                            with col2:
                                st.metric("🖼️ Media Records", len(media_df) if not media_df.empty else 0)
                            with col3:
                                st.metric("🎨 Color Records", len(colors_df) if not colors_df.empty else 0)
                        
                        else:
                            st.info(f"No records found for {selected_classification}")
                        
                except Exception as e:
                    st.error(f"Preview query failed: {e}")
                finally:
                    if conn:
                        conn.close()
            else:
                st.error("Could not connect to database")
    
    with col3:
        if st.button("📊 Show Statistics"):
            conn = get_db_connection_with_retry()
            if conn:
                try:
                    with st.spinner("Calculating comprehensive statistics..."):
                        # Enhanced statistics query covering all three tables
                        stats_query = f"""
                        SELECT 
                            COUNT(DISTINCT am.id) as total_artifacts,
                            COUNT(DISTINCT am.culture) as unique_cultures,
                            COUNT(DISTINCT am.period) as unique_periods,
                            COUNT(DISTINCT am.department) as unique_departments,
                            COUNT(DISTINCT am.century) as unique_centuries,
                            COUNT(DISTINCT am.medium) as unique_mediums,
                            MIN(am.accessionyear) as earliest_acquisition,
                            MAX(am.accessionyear) as latest_acquisition,
                            AVG(ame.imagecount) as avg_images,
                            AVG(ame.mediacount) as avg_media,
                            AVG(ame.colorcount) as avg_colors,
                            COUNT(DISTINCT ac.hue) as unique_color_hues,
                            COUNT(ac.objectid) as total_color_records
                        FROM artifact_metadata am
                        LEFT JOIN artifact_media ame ON am.id = ame.objectid
                        LEFT JOIN artifact_colors ac ON am.id = ac.objectid
                        WHERE am.classification = '{selected_classification}'
                        """
                        
                        stats_df = pd.read_sql_query(stats_query, conn)
                        if not stats_df.empty:
                            st.subheader("📈 Comprehensive Statistics")
                            
                            # Convert to dictionary and display
                            stats_dict = stats_df.iloc[0].to_dict()
                            
                            # Format the statistics nicely
                            formatted_stats = {}
                            for key, value in stats_dict.items():
                                if pd.isna(value):
                                    formatted_stats[key] = "N/A"
                                elif isinstance(value, float):
                                    formatted_stats[key] = round(value, 2)
                                else:
                                    formatted_stats[key] = value
                            
                            st.json(formatted_stats)
                        else:
                            st.info("No statistics available")
                except Exception as e:
                    st.error(f"Statistics query failed: {e}")
                finally:
                    if conn:
                        conn.close()
            else:
                st.error("Could not connect to database")

# ENHANCED SQL Analytics page with ALL 25+ QUERIES
elif page == "🔍 SQL Analytics":
    st.header("🔍 SQL Analytics & Queries")
    st.info("**Complete set of 25+ predefined queries covering all 3 database tables**")
    
    # COMPLETE QUERY SET - All 25+ queries from project requirements
    query_categories = {
        "🏺 Metadata Queries (5 queries)": {
            "1. Byzantine 11th Century Artifacts": """
                SELECT id, title, culture, century, medium, department 
                FROM artifact_metadata 
                WHERE culture = 'Byzantine' AND century = '11th century'
                ORDER BY title
            """,
            "2. Unique Cultures List": """
                SELECT DISTINCT culture 
                FROM artifact_metadata 
                WHERE culture IS NOT NULL 
                ORDER BY culture
            """,
            "3. Archaic Period Artifacts": """
                SELECT id, title, period, culture, classification 
                FROM artifact_metadata 
                WHERE period = 'Archaic period'
                ORDER BY title
            """,
            "4. Artifacts by Accession Year": """
                SELECT title, accessionyear, accessionmethod 
                FROM artifact_metadata 
                WHERE accessionyear IS NOT NULL 
                ORDER BY accessionyear DESC 
                LIMIT 100
            """,
            "5. Artifacts Count per Department": """
                SELECT department, COUNT(*) as artifact_count 
                FROM artifact_metadata 
                WHERE department IS NOT NULL 
                GROUP BY department 
                ORDER BY artifact_count DESC
            """
        },
        
        "🖼️ Media Queries (5 queries)": {
            "6. Artifacts with >3 Images": """
                SELECT am.title, ame.imagecount, am.classification 
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                WHERE ame.imagecount > 3 
                ORDER BY ame.imagecount DESC
                LIMIT 100
            """,
            "7. Average Rank of Artifacts": """
                SELECT AVG(`rank`) as average_rank, 
                       COUNT(*) as total_ranked_artifacts,
                       MIN(`rank`) as min_rank,
                       MAX(`rank`) as max_rank
                FROM artifact_media 
                WHERE `rank` IS NOT NULL
            """,
            "8. Media Count > Color Count": """
                SELECT am.title, ame.mediacount, ame.colorcount,
                       (ame.mediacount - ame.colorcount) as difference
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                WHERE ame.mediacount > ame.colorcount 
                ORDER BY difference DESC
                LIMIT 100
            """,
            "9. Artifacts Created 1500-1600": """
                SELECT am.title, ame.datebegin, ame.dateend, am.culture
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                WHERE ame.datebegin >= 1500 AND ame.dateend <= 1600
                ORDER BY ame.datebegin
            """,
            "10. Artifacts with No Media Files": """
                SELECT COUNT(*) as no_media_count,
                       (COUNT(*) * 100.0 / (SELECT COUNT(*) FROM artifact_media)) as percentage
                FROM artifact_media 
                WHERE mediacount = 0 OR mediacount IS NULL
            """
        },
        
        "🎨 Color Queries (5 queries)": {
            "11. All Distinct Hues": """
                SELECT DISTINCT hue, COUNT(*) as usage_count
                FROM artifact_colors 
                WHERE hue IS NOT NULL 
                GROUP BY hue
                ORDER BY usage_count DESC
            """,
            "12. Top 5 Most Used Colors": """
                SELECT hue, COUNT(*) as frequency,
                       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM artifact_colors), 2) as percentage
                FROM artifact_colors 
                WHERE hue IS NOT NULL 
                GROUP BY hue 
                ORDER BY frequency DESC 
                LIMIT 5
            """,
            "13. Average Coverage by Hue": """
                SELECT hue, 
                       AVG(percent) as avg_coverage,
                       COUNT(*) as occurrences,
                       MIN(percent) as min_coverage,
                       MAX(percent) as max_coverage
                FROM artifact_colors 
                WHERE hue IS NOT NULL AND percent IS NOT NULL 
                GROUP BY hue 
                ORDER BY avg_coverage DESC
                LIMIT 20
            """,
            "14. Colors for Specific Artifacts": """
                SELECT ac.objectid, am.title, ac.color, ac.hue, ac.percent, ac.css3
                FROM artifact_colors ac
                JOIN artifact_metadata am ON ac.objectid = am.id
                WHERE ac.objectid IN (SELECT id FROM artifact_metadata LIMIT 5)
                ORDER BY ac.objectid, ac.percent DESC
            """,
            "15. Total Color Entries Count": """
                SELECT COUNT(*) as total_color_entries,
                       COUNT(DISTINCT objectid) as artifacts_with_colors,
                       COUNT(DISTINCT hue) as unique_hues,
                       COUNT(DISTINCT color) as unique_color_codes
                FROM artifact_colors
            """
        },
        
        "🔗 Join-Based Queries (5 queries)": {
            "16. Byzantine Artifacts with Hues": """
                SELECT am.title, ac.hue, ac.percent, am.period
                FROM artifact_metadata am 
                JOIN artifact_colors ac ON am.id = ac.objectid 
                WHERE am.culture = 'Byzantine'
                ORDER BY am.title, ac.percent DESC
                LIMIT 100
            """,
            "17. Artifacts with Associated Hues": """
                SELECT am.title, ac.hue, am.classification, am.culture
                FROM artifact_metadata am 
                JOIN artifact_colors ac ON am.id = ac.objectid 
                WHERE ac.hue IS NOT NULL
                ORDER BY am.title
                LIMIT 150
            """,
            "18. Artifacts with Period and Media Rank": """
                SELECT am.title, am.culture, am.period, ame.rank
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                WHERE am.period IS NOT NULL AND ame.rank IS NOT NULL
                ORDER BY ame.rank
                LIMIT 100
            """,
            "19. Top 10 Grey Artifacts by Rank": """
                SELECT am.title, ame.rank, am.classification, ac.percent as grey_coverage
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                JOIN artifact_colors ac ON am.id = ac.objectid 
                WHERE ac.hue = 'Grey' AND ame.rank IS NOT NULL
                ORDER BY ame.rank 
                LIMIT 10
            """,
            "20. Classification Summary with Media": """
                SELECT am.classification, 
                       COUNT(am.id) as artifact_count,
                       AVG(ame.mediacount) as avg_media_count,
                       AVG(ame.imagecount) as avg_image_count,
                       AVG(ame.colorcount) as avg_color_count
                FROM artifact_metadata am 
                JOIN artifact_media ame ON am.id = ame.objectid 
                WHERE am.classification IS NOT NULL 
                GROUP BY am.classification 
                ORDER BY artifact_count DESC
            """
        },
        
        "🧠 Advanced Analytics (7+ queries)": {
            "21. Cultural Diversity Analysis": """
                SELECT culture, 
                       COUNT(*) as artifact_count,
                       COUNT(DISTINCT classification) as unique_classifications,
                       COUNT(DISTINCT period) as unique_periods,
                       COUNT(DISTINCT century) as unique_centuries
                FROM artifact_metadata 
                WHERE culture IS NOT NULL 
                GROUP BY culture 
                ORDER BY artifact_count DESC
                LIMIT 20
            """,
            "22. Time Period Distribution": """
                SELECT century, 
                       COUNT(*) as artifact_count,
                       COUNT(DISTINCT culture) as cultures_represented,
                       COUNT(DISTINCT classification) as classifications_present
                FROM artifact_metadata 
                WHERE century IS NOT NULL 
                GROUP BY century 
                ORDER BY artifact_count DESC
            """,
            "23. Acquisition Method Analysis": """
                SELECT accessionmethod, 
                       COUNT(*) as count,
                       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM artifact_metadata WHERE accessionmethod IS NOT NULL), 2) as percentage,
                       MIN(accessionyear) as earliest_year,
                       MAX(accessionyear) as latest_year
                FROM artifact_metadata 
                WHERE accessionmethod IS NOT NULL 
                GROUP BY accessionmethod 
                ORDER BY count DESC
            """,
            "24. Medium and Classification Analysis": """
                SELECT medium, classification, COUNT(*) as count,
                       COUNT(DISTINCT culture) as cultures_using_medium
                FROM artifact_metadata 
                WHERE medium IS NOT NULL AND classification IS NOT NULL
                GROUP BY medium, classification
                HAVING COUNT(*) > 5
                ORDER BY count DESC
                LIMIT 30
            """,
            "25. Color Richness by Classification": """
                SELECT am.classification,
                       COUNT(DISTINCT ac.hue) as unique_hues,
                       AVG(ac.percent) as avg_color_coverage,
                       COUNT(ac.objectid) as total_color_records,
                       COUNT(DISTINCT am.id) as artifacts_with_colors
                FROM artifact_metadata am
                JOIN artifact_colors ac ON am.id = ac.objectid
                WHERE am.classification IS NOT NULL
                GROUP BY am.classification
                ORDER BY unique_hues DESC
            """,
            "26. Comprehensive Three-Table Analysis": """
                SELECT am.culture, am.classification,
                       COUNT(DISTINCT am.id) as artifact_count,
                       AVG(ame.imagecount) as avg_images,
                       AVG(ame.mediacount) as avg_media,
                       COUNT(DISTINCT ac.hue) as unique_colors,
                       AVG(ac.percent) as avg_color_coverage
                FROM artifact_metadata am
                LEFT JOIN artifact_media ame ON am.id = ame.objectid
                LEFT JOIN artifact_colors ac ON am.id = ac.objectid
                WHERE am.culture IS NOT NULL AND am.classification IS NOT NULL
                GROUP BY am.culture, am.classification
                HAVING COUNT(DISTINCT am.id) > 10
                ORDER BY artifact_count DESC
                LIMIT 25
            """,
            "27. Color Trends by Time Period": """
                SELECT am.century, ac.hue, 
                       COUNT(*) as frequency,
                       AVG(ac.percent) as avg_coverage,
                       COUNT(DISTINCT am.id) as artifacts_using_color
                FROM artifact_metadata am
                JOIN artifact_colors ac ON am.id = ac.objectid
                WHERE am.century IS NOT NULL AND ac.hue IS NOT NULL
                GROUP BY am.century, ac.hue
                HAVING COUNT(*) > 3
                ORDER BY am.century, frequency DESC
            """
        }
    }
    
    # Query category selection
    selected_category = st.selectbox("Select Query Category:", list(query_categories.keys()))
    selected_query_name = st.selectbox("Select Query:", list(query_categories[selected_category].keys()))
    
    # Display selected query
    selected_query = query_categories[selected_category][selected_query_name]
    
    # Show query information
    st.subheader(f"📋 {selected_query_name}")
    st.code(selected_query, language='sql')
    
    # Execute query
    if st.button("▶️ Run Query", type="primary"):
        conn = get_db_connection_with_retry()
        if conn:
            try:
                with st.spinner("Executing query..."):
                    result_df = pd.read_sql_query(selected_query, conn)
                
                st.success(f"Query executed successfully! Found {len(result_df)} results.")
                
                # Show results with enhanced formatting
                if not result_df.empty:
                    st.dataframe(result_df, use_container_width=True)
                    
                    # Show query statistics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Rows Returned", len(result_df))
                    with col2:
                        st.metric("Columns", len(result_df.columns))
                    with col3:
                        numeric_cols = result_df.select_dtypes(include=['number']).columns
                        st.metric("Numeric Columns", len(numeric_cols))
                
                # Enhanced download option
                if not result_df.empty:
                    csv = result_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Results as CSV",
                        data=csv,
                        file_name=f"{selected_query_name.replace(' ', '_').replace('.', '').replace(':', '')}.csv",
                        mime="text/csv"
                    )
                
            except Exception as e:
                st.error(f"Query error: {e}")
                st.info("Try selecting a different query or check if the database tables exist.")
            finally:
                if conn:
                    conn.close()
        else:
            st.error("Could not connect to database")
    
    # Custom query section
    st.subheader("🔧 Custom SQL Query")
    st.markdown("**Write your own SQL queries to explore the data further**")
    custom_query = st.text_area("Write your own SQL query:", height=100, 
                               placeholder="Example: SELECT * FROM artifact_metadata WHERE culture = 'Chinese' LIMIT 10;")
    
    if st.button("▶️ Run Custom Query") and custom_query.strip():
        conn = get_db_connection_with_retry()
        if conn:
            try:
                with st.spinner("Executing custom query..."):
                    result_df = pd.read_sql_query(custom_query, conn)
                st.success(f"Custom query executed successfully! Found {len(result_df)} results.")
                st.dataframe(result_df, use_container_width=True)
                
                # Download option for custom queries
                if not result_df.empty:
                    csv = result_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Custom Results as CSV",
                        data=csv,
                        file_name="custom_query_results.csv",
                        mime="text/csv"
                    )
                    
            except Exception as e:
                st.error(f"Custom query error: {e}")
                st.info("Please check your SQL syntax and ensure the tables/columns exist.")
            finally:
                if conn:
                    conn.close()
        else:
            st.error("Could not connect to database")

# FIXED Visualizations page with proper connection handling
elif page == "📊 Visualizations":
    st.header("📊 Data Visualizations")
    
    conn = get_db_connection_with_retry()
    if conn:
        try:
            tab1, tab2, tab3 = st.tabs(["🏛️ Collections", "🎨 Colors", "📈 Analytics"])
            
            with tab1:
                try:
                    # Classification distribution
                    with st.spinner("Loading classification data..."):
                        classification_data = pd.read_sql_query("""
                            SELECT classification, COUNT(*) as count 
                            FROM artifact_metadata 
                            WHERE classification IS NOT NULL 
                            GROUP BY classification 
                            ORDER BY count DESC LIMIT 15
                        """, conn)
                    
                    if not classification_data.empty:
                        fig1 = px.pie(classification_data, values='count', names='classification', 
                                     title='Artifact Distribution by Classification')
                        st.plotly_chart(fig1, use_container_width=True)
                    else:
                        st.info("No classification data available")
                    
                    # Culture distribution
                    with st.spinner("Loading culture data..."):
                        culture_data = pd.read_sql_query("""
                            SELECT culture, COUNT(*) as count 
                            FROM artifact_metadata 
                            WHERE culture IS NOT NULL 
                            GROUP BY culture 
                            ORDER BY count DESC LIMIT 10
                        """, conn)
                    
                    if not culture_data.empty:
                        fig2 = px.bar(culture_data, x='culture', y='count', 
                                     title='Top 10 Cultures by Artifact Count')
                        fig2.update_xaxes(tickangle=45)
                        st.plotly_chart(fig2, use_container_width=True)
                    else:
                        st.info("No culture data available")
                        
                except Exception as e:
                    st.error(f"Collections visualization error: {e}")
            
            with tab2:
                try:
                    # Color hue distribution
                    with st.spinner("Loading color hue data..."):
                        color_data = pd.read_sql_query("""
                            SELECT hue, COUNT(*) as count 
                            FROM artifact_colors 
                            WHERE hue IS NOT NULL 
                            GROUP BY hue 
                            ORDER BY count DESC LIMIT 15
                        """, conn)
                    
                    if not color_data.empty:
                        fig3 = px.bar(color_data, x='hue', y='count', 
                                     title='Most Common Color Hues in Collection')
                        fig3.update_xaxes(tickangle=45)
                        st.plotly_chart(fig3, use_container_width=True)
                    else:
                        st.info("No color hue data available")
                    
                    # Average color coverage
                    with st.spinner("Loading color coverage data..."):
                        coverage_data = pd.read_sql_query("""
                            SELECT hue, AVG(percent) * 100 as avg_coverage 
                            FROM artifact_colors 
                            WHERE hue IS NOT NULL AND percent IS NOT NULL 
                            GROUP BY hue 
                            ORDER BY avg_coverage DESC LIMIT 10
                        """, conn)
                    
                    if not coverage_data.empty:
                        fig4 = px.bar(coverage_data, x='hue', y='avg_coverage', 
                                     title='Average Color Coverage by Hue (%)')
                        fig4.update_xaxes(tickangle=45)
                        st.plotly_chart(fig4, use_container_width=True)
                    else:
                        st.info("No color coverage data available")
                        
                except Exception as e:
                    st.error(f"Colors visualization error: {e}")
            
            with tab3:
                try:
                    # Media count analysis
                    with st.spinner("Loading media count data..."):
                        media_data = pd.read_sql_query("""
                            SELECT 
                                CASE 
                                    WHEN mediacount = 0 THEN 'No Media'
                                    WHEN mediacount BETWEEN 1 AND 5 THEN '1-5 Media'
                                    WHEN mediacount BETWEEN 6 AND 10 THEN '6-10 Media'
                                    ELSE '10+ Media'
                                END as media_range,
                                COUNT(*) as count
                            FROM artifact_media 
                            GROUP BY media_range
                        """, conn)
                    
                    if not media_data.empty:
                        fig5 = px.pie(media_data, values='count', names='media_range', 
                                     title='Artifacts by Media Count Range')
                        st.plotly_chart(fig5, use_container_width=True)
                    else:
                        st.info("No media count data available")
                        
                except Exception as e:
                    st.error(f"Analytics visualization error: {e}")
            
        except Exception as e:
            st.error(f"Visualization page error: {e}")
        finally:
            conn.close()
    else:
        st.error("Could not connect to database for visualizations")
        st.info("Please check your database connection and try again.")

# Enhanced Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**🏛️ Harvard Artifacts Collection**")
st.sidebar.markdown("*ETL & Analytics Platform*")
st.sidebar.markdown("Built with Streamlit")
st.sidebar.markdown(f"Database Records: 28,286+ artifacts")

# Enhanced sidebar info
with st.sidebar.expander("ℹ️ Application Features"):
    st.write("**Data Collection:**")
    st.write("• Real-time database queries")
    st.write("• **3-table preview system**")
    st.write("• Complete artifact analysis")
    st.write("• Enhanced statistics")
    st.write("")
    st.write("**SQL Analytics:**")
    st.write("• **27 predefined queries**")
    st.write("• 5 comprehensive categories")
    st.write("• Custom query execution")
    st.write("• CSV data export")
    st.write("")
    st.write("**Visualizations:**")
    st.write("• Interactive charts")
    st.write("• 201,066+ color analysis records")
    st.write("• Multi-dimensional analysis")

with st.sidebar.expander("📊 Database Schema"):
    st.write("**🏺 artifact_metadata (12 columns)**")
    st.write("• id, title, culture, period, century")
    st.write("• medium, dimensions, description")
    st.write("• department, classification")
    st.write("• accessionyear, accessionmethod")
    st.write("")
    st.write("**🖼️ artifact_media (7 columns)**")  
    st.write("• objectid, imagecount, mediacount")
    st.write("• colorcount, rank, datebegin, dateend")
    st.write("")
    st.write("**🎨 artifact_colors (6 columns)**")
    st.write("• objectid, color, spectrum")
    st.write("• hue, percent, css3")

with st.sidebar.expander("📈 Query Categories"):
    st.write("**🏺 Metadata Queries (5)**")
    st.write("**🖼️ Media Queries (5)**")
    st.write("**🎨 Color Queries (5)**")
    st.write("**🔗 Join-Based Queries (5)**")
    st.write("**🧠 Advanced Analytics (7+)**")
    st.write("")
    st.write("**Total: 27+ Queries Available**")

with st.sidebar.expander("🔧 Troubleshooting"):
    st.write("**If you see connection errors:**")
    st.write("1. Wait 30 seconds and retry")
    st.write("2. Refresh the browser page")
    st.write("3. Check internet connection")
    st.write("4. Database may be temporarily unavailable")
