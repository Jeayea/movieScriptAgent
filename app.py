import streamlit as st
import os
from writer_flow import build_graph, save_to_file, load_local_files, read_file_content

st.set_page_config(page_title="AI 连续剧编剧", layout="wide")
# st.title("🎬 AI 连续剧编剧")

with st.sidebar:
    st.header("⚙️ 设置")
    google_key = st.text_input("Google API Key", type="password")
    
    mode = st.radio("模式选择", ["🆕 新建剧本", "🔄 续写剧本"])
    
    style_options = ["好莱坞大片", "黑色电影", "悬疑惊悚", "赛博朋克", "情景喜剧"]
    selected_style = st.selectbox("风格", style_options)
    custom_style = st.text_input("自定义风格")
    final_style = custom_style if custom_style else selected_style

inputs = {}

if mode == "🆕 新建剧本":
    st.subheader("新建项目")
    user_topic = st.text_area("输入剧本创意/主题", height=100)
    inputs = {"mode": "new", "topic": user_topic, "style": final_style}
    
else:
    st.subheader("续写项目")
    files = load_local_files()
    if not files:
        st.warning("Output 目录下没有可续写的文件。请先新建一个。")
    else:
        selected_file = st.selectbox("选择要续写的旧剧本", files)
        user_instruction = st.text_area("输入续写方向 (例如: 写第二幕，主角遇到了...)")
        
        if selected_file:
            prev_content = read_file_content(selected_file)
            with st.expander("查看选中剧本内容"):
                st.text(prev_content[:1000] + "...")
            
            inputs = {
                "mode": "continue", 
                "topic": user_instruction, 
                "style": final_style,
                "previous_content": prev_content
            }

run_btn = st.button("开始生成", type="primary")

if run_btn and google_key:
    if not inputs.get("topic"):
        st.error("请输入主题或续写方向")
    else:
        os.environ["GOOGLE_API_KEY"] = google_key
        app = build_graph()
        
        status = st.status("正在运行...", expanded=True)
        final_state = {}
        
        try:
            for output in app.stream(inputs):
                for key, value in output.items():
                    final_state.update(value)
                    
                    if key == "researcher":
                        status.write(f"🔍 搜索关键词: {value.get('search_query')}")
                    elif key == "summarizer":
                        status.write("📚 已完成前情摘要")
                        with st.expander("查看摘要"):
                            st.write(value.get('summary'))
                    elif key == "architect":
                        status.write("📝 大纲已生成")
                        with st.expander("查看大纲"):
                            st.write(value.get('outline'))
                    elif key == "writer":
                        status.write("✍️ 剧本撰写完成")
            
            status.update(label="完成!", state="complete", expanded=False)
            
            if 'script' in final_state:
                full_text = f"# 新生成内容\n\n{final_state['script']}\n\n---\n# 依据的大纲\n{final_state['outline']}"
                saved_path = save_to_file(inputs['topic'], full_text, inputs['mode'])
                
                st.success(f"已保存: {saved_path}")
                st.markdown("## 🎬 生成结果")
                st.markdown(final_state['script'])
                
        except Exception as e:
            st.error(f"运行出错: {e}")

elif run_btn:
    st.error("请输入 Google API Key")