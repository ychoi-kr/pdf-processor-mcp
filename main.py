#!/usr/bin/env python3
"""
Minimal PDF Processor MCP Server

A simplified version focusing on core PDF operations without problematic dependencies.
"""

import asyncio
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, List
from zipfile import ZipFile

# Debug info
print("Starting Minimal PDF Processor MCP Server...", file=sys.stderr)

# MCP imports
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Core PDF processing imports (minimal set)
try:
    import fitz  # PyMuPDF - this is essential
    print("PyMuPDF imported successfully", file=sys.stderr)
    HAS_PYMUPDF = True
except ImportError as e:
    print(f"PyMuPDF not available: {e}", file=sys.stderr)
    HAS_PYMUPDF = False

try:
    from pypdf import PdfReader, PdfWriter
    print("pypdf imported successfully", file=sys.stderr)
    HAS_PYPDF = True
except ImportError as e:
    print(f"pypdf not available: {e}", file=sys.stderr)
    HAS_PYPDF = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger("minimal-pdf-processor")

server = Server("minimal-pdf-processor")

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file operations."""
    invalid_chars = r'[<>:"/\\|?*\x00-\x1f]'
    sanitized = re.sub(invalid_chars, '_', filename)
    return sanitized.strip()[:200]

def ensure_output_dir(output_dir: str) -> str:
    """Ensure output directory exists."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    return output_dir

@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """List available PDF processing tools."""
    print("Listing available tools...", file=sys.stderr)
    
    tools = [
        Tool(
            name="check_status",
            description="Check PDF processor server status and get detailed usage instructions for file-path-based PDF processing",
            inputSchema={
                "type": "object",
                "properties": {},
            }
        )
    ]
    
    if HAS_PYMUPDF:
        tools.extend([
            Tool(
                name="get_toc",
                description="Extract table of contents from PDF",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "pdf_path": {
                            "type": "string",
                            "description": "Path to the input PDF file"
                        }
                    },
                    "required": ["pdf_path"]
                }
            ),
            Tool(
                name="get_pdf_info",
                description="Get basic information about a PDF file",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "pdf_path": {
                            "type": "string",
                            "description": "Path to the input PDF file"
                        }
                    },
                    "required": ["pdf_path"]
                }
            )
        ])
        
        if HAS_PYPDF:
            tools.append(
                Tool(
                    name="extract_pages",
                    description="Extract specific page range from PDF to create a new PDF file (requires file system access)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pdf_path": {
                                "type": "string",
                                "description": "Full file system path to the input PDF file"
                            },
                            "output_path": {
                                "type": "string", 
                                "description": "Full file system path for the output PDF file (e.g., '/Users/username/Documents/chapter1.pdf')"
                            },
                            "start_page": {
                                "type": "integer",
                                "description": "Starting page number (1-indexed)",
                                "minimum": 1
                            },
                            "end_page": {
                                "type": "integer",
                                "description": "Ending page number (1-indexed)",
                                "minimum": 1
                            }
                        },
                        "required": ["pdf_path", "output_path", "start_page", "end_page"]
                    }
                )
            )
    
    print(f"Returning {len(tools)} tools", file=sys.stderr)
    return tools

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> List[TextContent]:
    """Handle tool calls."""
    print(f"Handling tool call: {name}", file=sys.stderr)
    
    try:
        if name == "check_status":
            status_msg = "📄 PDF Processor Server Status\n\n"
            status_msg += f"PyMuPDF (fitz): {'✓ Available' if HAS_PYMUPDF else '✗ Not available'}\n"
            status_msg += f"pypdf: {'✓ Available' if HAS_PYPDF else '✗ Not available'}\n\n"
            
            status_msg += "🔧 Usage Instructions:\n"
            status_msg += "❗ IMPORTANT: This server works with FILE PATHS, not uploaded files!\n"
            status_msg += "   Do NOT upload PDFs to Claude - provide file system paths instead.\n\n"
            
            status_msg += "📋 For PDF Chapter Splitting:\n"
            status_msg += "1. 🔍 First locate your PDF file path\n"
            status_msg += "2. 🧐 Use 'analyze_pdf_for_splitting' to see chapter structure\n"
            status_msg += "3. ✂️  Use 'extract_pages' to split by discovered chapters\n\n"
            
            status_msg += "💡 Quick Start Examples:\n"
            status_msg += "• Windows: analyze_pdf_for_splitting({'pdf_path': 'C:\\\\Documents\\\\book.pdf'})\n"
            status_msg += "• macOS: analyze_pdf_for_splitting({'pdf_path': '/Users/name/Documents/book.pdf'})\n"
            status_msg += "• Linux: analyze_pdf_for_splitting({'pdf_path': '/home/user/documents/book.pdf'})\n\n"
            
            if not HAS_PYMUPDF:
                status_msg += "⚠️  To install PyMuPDF: pip install PyMuPDF\n"
            if not HAS_PYPDF:
                status_msg += "⚠️  To install pypdf: pip install pypdf\n"
                
            return [TextContent(type="text", text=status_msg)]
        
        elif name == "analyze_pdf_for_splitting":
            return await _analyze_pdf_for_splitting(arguments)
            
        elif name == "get_pdf_info":
            return await _get_pdf_info(arguments)
            
        elif name == "get_toc":
            return await _get_toc(arguments)
            
        elif name == "extract_pages":
            return await _extract_pages(arguments)
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        error_msg = f"Error in tool {name}: {str(e)}"
        print(error_msg, file=sys.stderr)
        return [TextContent(type="text", text=error_msg)]

async def _analyze_pdf_for_splitting(args: dict) -> List[TextContent]:
    """Comprehensive analysis of PDF for chapter splitting."""
    if not HAS_PYMUPDF:
        return [TextContent(type="text", text="PyMuPDF not available")]
    
    pdf_path = args["pdf_path"]
    
    if not os.path.exists(pdf_path):
        return [TextContent(type="text", text=f"❌ PDF file not found: {pdf_path}\n\n💡 Make sure to provide the full file system path, not upload the file.\n\nExample paths:\n• Windows: C:\\Documents\\book.pdf\n• macOS/Linux: /Users/username/Documents/book.pdf")]
    
    try:
        doc = fitz.open(pdf_path)
        
        analysis = f"📄 PDF Splitting Analysis: {os.path.basename(pdf_path)}\n"
        analysis += f"📁 File path: {pdf_path}\n\n"
        
        # Basic info
        analysis += f"📊 Basic Information:\n"
        analysis += f"• Total pages: {doc.page_count}\n"
        analysis += f"• Title: {doc.metadata.get('title', 'N/A')}\n"
        analysis += f"• Author: {doc.metadata.get('author', 'N/A')}\n\n"
        
        # TOC analysis
        toc = doc.get_toc()
        if toc:
            analysis += f"📑 Table of Contents Found ({len(toc)} entries):\n"
            chapters = []
            for i, (level, title, page) in enumerate(toc):
                if level == 1:  # Top-level chapters
                    # Find end page
                    end_page = doc.page_count
                    for j in range(i + 1, len(toc)):
                        if toc[j][0] == 1:
                            end_page = toc[j][2] - 1
                            break
                    
                    chapters.append({
                        'title': title,
                        'start': page,
                        'end': end_page,
                        'pages': end_page - page + 1
                    })
                    
                    analysis += f"  📖 Chapter: {title}\n"
                    analysis += f"     Pages: {page}-{end_page} ({end_page - page + 1} pages)\n"
            
            analysis += f"\n🔧 Ready for Splitting:\n"
            analysis += f"Found {len(chapters)} main chapters that can be extracted.\n"
            analysis += f"Use the 'extract_pages' tool with the page ranges shown above.\n\n"
            
            analysis += f"💡 Example extraction command:\n"
            if chapters:
                first_chapter = chapters[0]
                chapter_title = first_chapter['title'][:20]
                output_filename = pdf_path.replace('.pdf', f'_chapter1_{chapter_title}.pdf')
                analysis += f"extract_pages:\n"
                analysis += f"  pdf_path: {pdf_path}\n"
                analysis += f"  output_path: {output_filename}\n"
                analysis += f"  start_page: {first_chapter['start']}\n"
                analysis += f"  end_page: {first_chapter['end']}\n"
        else:
            analysis += f"⚠️  No Table of Contents Found\n"
            analysis += f"This PDF doesn't have bookmarks/chapters defined.\n\n"
            analysis += f"📋 Alternative splitting options:\n"
            analysis += f"• Split by page ranges (e.g., every 10-20 pages)\n"
            analysis += f"• Split by equal sections (e.g., {doc.page_count//3} pages each)\n"
            analysis += f"• Manual page range specification\n\n"
            
            analysis += f"💡 Example manual split:\n"
            analysis += f"extract_pages:\n"
            analysis += f"  pdf_path: {pdf_path}\n"
            analysis += f"  output_path: {pdf_path.replace('.pdf', '_part1.pdf')}\n"
            analysis += f"  start_page: 1\n"
            analysis += f"  end_page: {min(20, doc.page_count)}\n"
        
        doc.close()
        return [TextContent(type="text", text=analysis)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error analyzing PDF: {str(e)}")]
    """Get basic PDF information."""
    if not HAS_PYMUPDF:
        return [TextContent(type="text", text="PyMuPDF not available")]
    
    pdf_path = args["pdf_path"]
    
    if not os.path.exists(pdf_path):
        return [TextContent(type="text", text=f"PDF file not found: {pdf_path}")]
    
    try:
        doc = fitz.open(pdf_path)
        
        info = f"PDF Information for: {os.path.basename(pdf_path)}\n"
        info += f"File path: {pdf_path}\n\n"
        info += f"Pages: {doc.page_count}\n"
        info += f"Title: {doc.metadata.get('title', 'N/A')}\n"
        info += f"Author: {doc.metadata.get('author', 'N/A')}\n"
        info += f"Subject: {doc.metadata.get('subject', 'N/A')}\n"
        info += f"Creator: {doc.metadata.get('creator', 'N/A')}\n"
        info += f"Producer: {doc.metadata.get('producer', 'N/A')}\n"
        
        # Check if it has TOC
        toc = doc.get_toc()
        info += f"Table of Contents: {'Yes' if toc else 'No'}"
        if toc:
            info += f" ({len(toc)} entries)"
        
        doc.close()
        return [TextContent(type="text", text=info)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error reading PDF: {str(e)}")]

async def _get_toc(args: dict) -> List[TextContent]:
    """Extract table of contents."""
    if not HAS_PYMUPDF:
        return [TextContent(type="text", text="PyMuPDF not available")]
    
    pdf_path = args["pdf_path"]
    
    if not os.path.exists(pdf_path):
        return [TextContent(type="text", text=f"PDF file not found: {pdf_path}")]
    
    try:
        doc = fitz.open(pdf_path)
        toc = doc.get_toc()
        doc.close()
        
        if not toc:
            return [TextContent(type="text", text="No table of contents found")]
        
        toc_text = f"Table of Contents ({len(toc)} entries):\n\n"
        for level, title, page in toc:
            indent = "  " * (level - 1)
            toc_text += f"{indent}- {title} (Page {page})\n"
        
        return [TextContent(type="text", text=toc_text)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error extracting TOC: {str(e)}")]

async def _extract_pages(args: dict) -> List[TextContent]:
    """Extract page range using pypdf."""
    if not HAS_PYPDF:
        return [TextContent(type="text", text="pypdf not available")]
    
    pdf_path = args["pdf_path"]
    output_path = args["output_path"]
    start_page = args["start_page"]
    end_page = args["end_page"]
    
    if not os.path.exists(pdf_path):
        return [TextContent(type="text", text=f"PDF file not found: {pdf_path}")]
    
    try:
        reader = PdfReader(pdf_path)
        
        if start_page > len(reader.pages) or end_page > len(reader.pages):
            return [TextContent(type="text", text=f"Page numbers exceed document length ({len(reader.pages)} pages)")]
        
        writer = PdfWriter()
        
        for page_num in range(start_page - 1, end_page):
            writer.add_page(reader.pages[page_num])
        
        with open(output_path, "wb") as output_file:
            writer.write(output_file)
        
        return [TextContent(
            type="text",
            text=f"Successfully extracted pages {start_page}-{end_page} to {output_path}"
        )]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error extracting pages: {str(e)}")]

async def main():
    """Main entry point."""
    print("Starting server...", file=sys.stderr)
    
    try:
        # Use the simpler initialization method
        options = server.create_initialization_options()
        async with stdio_server() as (read_stream, write_stream):
            print("Server running...", file=sys.stderr)
            await server.run(read_stream, write_stream, options)
    except Exception as e:
        print(f"Server error: {e}", file=sys.stderr)
        raise

if __name__ == "__main__":
    asyncio.run(main())