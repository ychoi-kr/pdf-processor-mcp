# PDF Processor MCP Server

A Model Context Protocol (MCP) server that provides PDF processing capabilities including information extraction, table of contents parsing, and page-based splitting.

## Features

- **PDF Information**: Extract metadata, page count, and document properties
- **Table of Contents**: Parse and display PDF bookmarks/chapters
- **Page Extraction**: Split PDF files by page ranges
- **Cross-platform**: Works on Windows, macOS, and Linux

## Important Usage Notes

⚠️ **This server works with FILE PATHS, not uploaded content**

- Do NOT upload PDF files to Claude Desktop when using this server
- Use file system paths (e.g., `C:\Documents\book.pdf` or `/Users/username/Documents/book.pdf`)
- Combine with Filesystem MCP for complete file management workflow

## Installation

```bash
# Install required dependencies
pip install mcp PyMuPDF pypdf

# Optional: For Markdown to PDF conversion
pip install mistune weasyprint
```

## Configuration

Add to your Claude Desktop configuration (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "pdf-processor": {
      "command": "python",
      "args": ["path/to/main.py"]
    }
  }
}
```

## Available Tools

### 1. `check_status`
Check server status and see usage instructions.

**Usage**: Just call without parameters

### 2. `get_pdf_info` 
Get basic information about a PDF file.

**Parameters**:
- `pdf_path` (required): Full file system path to PDF

**Example**:
```
pdf-processor:get_pdf_info
pdf_path: /Users/username/Documents/manual.pdf
```

### 3. `get_toc`
Extract table of contents from PDF.

**Parameters**:
- `pdf_path` (required): Full file system path to PDF

**Example**:
```
pdf-processor:get_toc
pdf_path: /Users/username/Documents/textbook.pdf
```

### 4. `extract_pages`
Extract specific page range to create new PDF.

**Parameters**:
- `pdf_path` (required): Input PDF file path
- `output_path` (required): Output PDF file path  
- `start_page` (required): Starting page (1-indexed)
- `end_page` (required): Ending page (1-indexed)

**Example**:
```
pdf-processor:extract_pages
pdf_path: /Users/username/Documents/book.pdf
output_path: /Users/username/Documents/chapter1.pdf
start_page: 1
end_page: 25
```

## Typical Workflow

### 1. Locate PDF Files
Use Filesystem MCP to find PDF files:
```
filesystem:search_files
path: /Users/username/Documents
pattern: *.pdf
```

### 2. Analyze PDF Structure  
```
pdf-processor:get_pdf_info
pdf_path: /Users/username/Documents/book.pdf
```

### 3. Check Table of Contents
```
pdf-processor:get_toc  
pdf_path: /Users/username/Documents/book.pdf
```

### 4. Split by Chapters
Based on TOC information, extract chapters:
```
pdf-processor:extract_pages
pdf_path: /Users/username/Documents/book.pdf
output_path: /Users/username/Documents/chapter1.pdf
start_page: 1
end_page: 25
```

## Integration with Other MCP Servers

This server works best when combined with:

- **Filesystem MCP**: For file discovery and management
- **Editor MCP**: For batch processing scripts
- **Shell MCP**: For file organization automation

## Error Handling

Common issues and solutions:

1. **"PDF file not found"**: Check file path is correct and accessible
2. **"PyMuPDF not available"**: Install dependencies with `pip install PyMuPDF`
3. **"No table of contents found"**: PDF doesn't have bookmarks - use page numbers instead
4. **Permission errors**: Ensure read/write access to input and output directories

## Limitations

- Requires local file system access
- Cannot process PDFs from URLs directly
- TOC extraction depends on PDF having proper bookmarks
- Page extraction creates new files (doesn't modify originals)

## Dependencies

- **PyMuPDF (fitz)**: Core PDF processing
- **pypdf**: Page extraction and manipulation  
- **mcp**: Model Context Protocol SDK

## Contributing

To extend functionality:

1. Add new tools to the `@server.list_tools()` handler
2. Implement corresponding functions following the pattern
3. Update error handling and logging
4. Test with various PDF types

## License

MIT License